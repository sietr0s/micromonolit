# src/cli.py
import typer
import asyncio
import json
from pathlib import Path
from typing import Optional, List
import logging

from src.config import load_config, load_api_credentials
from src.providers import create_provider
from src.rlm_algorithm import RLMAlgorithm
from src.repl import REPLManager
from runtime.runtime import PythonRuntime

app = typer.Typer()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@app.command()
def run(
    problem: str = typer.Argument(..., help="Problem to solve"),
    config: Optional[str] = typer.Option(None, "--config", "-c", help="Path to rlm_config.yaml"),
    provider: str = typer.Option("openai", "--provider", "-p", help="LLM provider (openai, anthropic, google, custom)"),
    model: Optional[str] = typer.Option(None, "--model", "-m", help="Model name (overrides config)"),
    max_iterations: int = typer.Option(20, "--max-iterations", help="Maximum iterations"),
    max_sub_queries: int = typer.Option(50, "--max-sub-queries", help="Maximum sub-queries per iteration"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable verbose logging"),
):
    """
    Run RLM algorithm to solve a problem.
    """
    if verbose:
        logger.setLevel(logging.DEBUG)
    
    # Load configuration
    config_obj = load_config(Path(config)) if config else load_config()
    
    # Update config with CLI options
    if max_iterations:
        config_obj.max_iterations = max_iterations
    if max_sub_queries:
        config_obj.max_sub_queries = max_sub_queries
    if model:
        config_obj.sub_model = model
    
    # Load API credentials
    credentials = load_api_credentials()
    
    if provider not in credentials:
        logger.error(f"API key for provider '{provider}' not found. Set {provider.upper()}_API_KEY environment variable or in ~/.rlm/credentials")
        raise typer.Exit(1)
    
    # Create provider
    api_key = credentials[provider]
    provider_instance = create_provider(
        provider,
        api_key,
        base_url=credentials.get("base_url") if provider == "custom" else None
    )
    
    # Create runtime
    repl = REPLManager()
    runtime = PythonRuntime(repl)
    
    # Create algorithm
    algorithm = RLMAlgorithm(
        provider=provider_instance,
        runtime=runtime,
        config=config_obj.dict()
    )
    
    # Solve
    logger.info(f"Solving problem with {provider} using model {model or config_obj.sub_model or 'default'}")
    result = asyncio.run(algorithm.solve(problem))
    
    # Print result
    print(json.dumps(result, indent=2, ensure_ascii=False))

@app.command()
def interactive(
    config: Optional[str] = typer.Option(None, "--config", "-c", help="Path to rlm_config.yaml"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable verbose logging"),
):
    """
    Start interactive RLM session.
    """
    if verbose:
        logger.setLevel(logging.DEBUG)
    
    config_obj = load_config(Path(config)) if config else load_config()
    credentials = load_api_credentials()
    
    # Create REPL for interactive use
    repl = REPLManager()
    asyncio.run(repl.start())
    
    print("RLM Interactive Mode (type 'exit' to quit, 'clear' to reset)")
    print("=" * 60)
    
    while True:
        try:
            user_input = input("\n> ").strip()
            
            if user_input.lower() in ["exit", "quit"]:
                break
            elif user_input.lower() == "clear":
                asyncio.run(repl.reset())
                print("REPL reset")
                continue
            elif not user_input:
                continue
            
            # Execute in REPL
            result = asyncio.run(repl.exec(user_input))
            
            if result.get("type") == "error":
                print(f"Error: {result.get('message', 'Unknown error')}")
            elif "content" in result:
                print(result["content"])
            else:
                print(result)
                
        except KeyboardInterrupt:
            print("\nUse 'exit' to quit")
        except EOFError:
            break
    
    asyncio.run(repl.exit())

@app.command()
def benchmark(
    problems_file: str = typer.Argument(..., help="JSON file with problems list"),
    config: Optional[str] = typer.Option(None, "--config", "-c", help="Path to rlm_config.yaml"),
    output: str = typer.Option("results.json", "--output", "-o", help="Output file for results"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable verbose logging"),
):
    """
    Run benchmark on multiple problems from a JSON file.
    Expected format: [{"problem": "...", "expected": "..."}]
    """
    if verbose:
        logger.setLevel(logging.DEBUG)
    
    # Load problems
    try:
        with open(problems_file, 'r') as f:
            problems = json.load(f)
        if not isinstance(problems, list):
            raise ValueError("Expected list of problem objects")
    except Exception as e:
        logger.error(f"Failed to load problems file: {e}")
        raise typer.Exit(1)
    
    # Load config and credentials
    config_obj = load_config(Path(config)) if config else load_config()
    credentials = load_api_credentials()
    
    # Create provider
    provider_name = "openai"  # TODO: make configurable
    if provider_name not in credentials:
        logger.error(f"API key for '{provider_name}' not found")
        raise typer.Exit(1)
    
    api_key = credentials[provider_name]
    provider_instance = create_provider(provider_name, api_key)
    
    results = []
    
    for i, item in enumerate(problems):
        problem = item.get("problem", "")
        expected = item.get("expected", "")
        
        logger.info(f"Running benchmark {i+1}/{len(problems)}: {problem[:100]}...")
        
        # Create fresh runtime for each problem
        repl = REPLManager()
        runtime = PythonRuntime(repl)
        algorithm = RLMAlgorithm(
            provider=provider_instance,
            runtime=runtime,
            config=config_obj.dict()
        )
        
        try:
            result = asyncio.run(algorithm.solve(problem))
            success = "FINAL" in result.get("content", "") or expected.lower() in result.get("content", "").lower()
            
            results.append({
                "index": i,
                "problem": problem,
                "expected": expected,
                "result": result,
                "success": success,
                "duration": result.get("duration", 0)
            })
            
        except Exception as e:
            logger.error(f"Failed to solve problem: {e}")
            results.append({
                "index": i,
                "problem": problem,
                "error": str(e),
                "success": False
            })
    
    # Save results
    with open(output, 'w') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    # Print summary
    successful = sum(1 for r in results if r.get("success", False))
    logger.info(f"Benchmark complete: {successful}/{len(results)} succeeded")
    logger.info(f"Results saved to {output}")

def main():
    """Main entry point for the CLI"""
    app()

if __name__ == "__main__":
    main()
