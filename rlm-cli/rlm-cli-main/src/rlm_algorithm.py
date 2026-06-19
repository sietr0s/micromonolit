# src/rlm_algorithm.py
import asyncio
import logging
from typing import List, Optional, Dict, Any
from src.providers import LLMProvider
from runtime.runtime import PythonRuntime

logger = logging.getLogger(__name__)

class RLMAlgorithm:
    """
    Recursive Language Models Algorithm 1 (from arXiv:2512.24601).
    
    The algorithm iteratively solves problems by:
    1. Executing Python code to explore/analyze
    2. Using LLM to generate sub-queries when stuck
    3. Recursively applying the algorithm to sub-problems
    """
    
    def __init__(self, provider: LLMProvider, runtime: PythonRuntime, config: dict):
        self.provider = provider
        self.runtime = runtime
        self.config = config
        self.max_iterations = config.get("max_iterations", 20)
        self.max_sub_queries = config.get("max_sub_queries", 50)
        self.truncate_len = config.get("truncate_len", 5000)
        self.metadata_preview_lines = config.get("metadata_preview_lines", 20)
        self.sub_model = config.get("sub_model")
    
    async def solve(self, problem: str) -> Dict[str, Any]:
        """
        Main entry point for solving a problem.
        Returns final answer and context.
        """
        logger.info(f"Starting RLM solve for: {problem[:100]}...")
        
        # Initialize context
        await self.runtime.start()
        
        try:
            # Step 1: Initial exploration
            await self._initial_exploration(problem)
            
            # Step 2: Main iteration loop
            for iteration in range(self.max_iterations):
                logger.info(f"Iteration {iteration + 1}/{self.max_iterations}")
                
                # Check if we have a solution
                solution = await self._check_solution(problem)
                if solution:
                    return await self._finalize(solution)
                
                # Generate sub-queries if needed
                sub_queries = await self._generate_sub_queries(problem)
                if sub_queries:
                    # Recursively solve sub-queries
                    sub_results = await self._solve_sub_queries(problem, sub_queries)
                    
                    # Integrate results into context
                    await self._integrate_sub_results(problem, sub_results)
                else:
                    # No sub-queries, try to generate final answer
                    final = await self._generate_final_answer(problem)
                    if final:
                        return await self._finalize(final)
            
            # Max iterations reached
            return await self._finalize(
                "Max iterations reached without finding a complete answer."
            )
            
        finally:
            await self.runtime.exit()
    
    async def _initial_exploration(self, problem: str) -> None:
        """Initial code to explore the problem"""
        exploration_code = f"""
# Initial exploration of problem:
# Problem: {problem}
print("Starting RLM algorithm...")
print("Problem:", {repr(problem)})
"""
        await self.runtime.exec(exploration_code)
    
    async def _check_solution(self, problem: str) -> Optional[str]:
        """
        Check if we already have a solution in context.
        This is a placeholder - real implementation would analyze output.
        """
        # In real implementation, we'd look for "FINAL" marker or specific output
        return None
    
    async def _generate_sub_queries(self, problem: str) -> List[str]:
        """
        Use LLM to generate sub-queries when stuck.
        """
        prompt = f"""
Given the problem: {problem}

Generate up to {self.max_sub_queries} sub-queries that would help solve this problem.
Return as a JSON list of strings.
"""
        
        try:
            response = await self.provider.complete(
                model=self.sub_model or "gpt-4",
                prompt=prompt,
                system="You are a helpful problem solver. Return only valid JSON."
            )
            
            # Parse JSON from response (might be wrapped in markdown)
            json_start = response.find("[")
            json_end = response.rfind("]") + 1
            if json_start != -1 and json_end != -1:
                import json
                queries = json.loads(response[json_start:json_end])
                if isinstance(queries, list):
                    return [str(q) for q in queries[:self.max_sub_queries]]
        except Exception as e:
            logger.error(f"Failed to generate sub-queries: {e}")
        
        return []
    
    async def _solve_sub_queries(self, problem: str, sub_queries: List[str]) -> List[Dict]:
        """
        Recursively solve sub-queries.
        """
        results = []
        for i, query in enumerate(sub_queries):
            logger.info(f"Solving sub-query {i+1}/{len(sub_queries)}: {query[:100]}...")
            
            # Create a sub-problem
            sub_problem = f"For main problem '{problem}': {query}"
            
            # In this simplified version, we just execute code to explore
            code = f"""
# Sub-query {i+1}: {query}
print("Exploring:", {repr(query)})
# TODO: Add code to explore this aspect
"""
            result = await self.runtime.exec(code)
            results.append({
                "query": query,
                "result": result,
                "success": result.get("type") != "error"
            })
        
        return results
    
    async def _integrate_sub_results(self, problem: str, sub_results: List[Dict]) -> None:
        """Integrate sub-query results into context"""
        # Store results in context variables
        results_data = {
            "main_problem": problem,
            "sub_results": sub_results
        }
        
        # Save to a variable for later analysis
        await self.runtime.define_var("_rlm_results", results_data)
        
        # Print summary
        successful = sum(1 for r in sub_results if r.get("success"))
        total = len(sub_results)
        logger.info(f"Integrated {successful}/{total} successful sub-results")
    
    async def _generate_final_answer(self, problem: str) -> Optional[str]:
        """
        Generate final answer from current context.
        """
        # Get context
        context = await self.runtime.repl.get_context()
        context_str = "\n".join(context[-self.metadata_preview_lines:])
        
        prompt = f"""
Based on the following exploration context, provide a final answer to: {problem}

Context:
{context_str[:self.truncate_len]}

If you have a complete answer, output it wrapped in FINAL tags:
<FINAL>
Your answer here
</FINAL>

If you need more information, say "NEED_MORE".
"""
        
        try:
            response = await self.provider.complete(
                model=self.sub_model or "gpt-4",
                prompt=prompt,
                system="You are a precise answer generator."
            )
            
            # Extract FINAL content if present
            if "<FINAL>" in response and "</FINAL>" in response:
                start = response.find("<FINAL>") + 7
                end = response.find("</FINAL>")
                return response[start:end].strip()
        except Exception as e:
            logger.error(f"Failed to generate final answer: {e}")
        
        return None
    
    async def _finalize(self, answer: str) -> Dict[str, Any]:
        """Finalize and return result"""
        return await self.runtime.final_output(answer)
