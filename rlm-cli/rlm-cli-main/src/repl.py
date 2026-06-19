# src/repl.py
import subprocess
import asyncio
import json
import os
from pathlib import Path
from typing import Optional, AsyncIterator, Dict, Any, List
import logging
import signal
import time

logger = logging.getLogger(__name__)

class REPLManager:
    """
    Manages a Python REPL subprocess with JSON line-delimited protocol.
    Supports: exec, set_context, get_context, reset, exit.
    """
    
    def __init__(self, python_path: str = "python3"):
        self.python_path = python_path
        self.process: Optional[subprocess.Popen] = None
        self.stdin: Optional[Any] = None
        self.stdout: Optional[Any] = None
        self.stderr: Optional[Any] = None
        self._reader_task: Optional[asyncio.Task] = None
        self._queue: Optional[asyncio.Queue] = None
        self.context: List[str] = []
        self._lock = asyncio.Lock()
        self._started = False
    
    async def start(self) -> None:
        """Start the Python REPL subprocess"""
        if self._started:
            return
        
        try:
            self.process = subprocess.Popen(
                [self.python_path, "-i"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
                env={**os.environ, "PYTHONPATH": str(Path(__file__).parent.parent)},
                start_new_session=True  # Create new process group for easy termination
            )
            
            self.stdin = self.process.stdin
            self.stdout = self.process.stdout
            self.stderr = self.process.stderr
            
            # Wait for REPL to be ready
            await self._wait_for_prompt()
            
            # Start reader task
            self._queue = asyncio.Queue()
            self._reader_task = asyncio.create_task(self._read_output())
            
            self._started = True
            logger.info("REPL started successfully")
            
        except Exception as e:
            logger.error(f"Failed to start REPL: {e}")
            raise
    
    async def _wait_for_prompt(self) -> None:
        """Wait for Python REPL prompt (>>> or ... )"""
        start_time = time.time()
        while time.time() - start_time < 5.0:  # 5 second timeout
            line = self.stdout.readline()
            if not line:
                break
            if line.strip() in [">>>", "..."]:
                logger.debug(f"REPL prompt detected: {repr(line.strip())}")
                return
            # Clear the line to avoid blocking
            await asyncio.sleep(0.1)
        raise TimeoutError("REPL did not start within 5 seconds")
    
    async def _read_output(self) -> None:
        """Background task to read output from REPL"""
        try:
            while self.process and self.process.poll() is None:
                line = await asyncio.get_event_loop().run_in_executor(None, self.stdout.readline)
                if not line:
                    break
                line = line.strip()
                if line:
                    try:
                        # Try to parse as JSON first
                        data = json.loads(line)
                        await self._queue.put(data)
                    except json.JSONDecodeError:
                        # Plain text output (e.g., print statements)
                        await self._queue.put({"type": "output", "content": line})
        except Exception as e:
            logger.error(f"Error reading REPL output: {e}")
    
    async def send_command(self, command: Dict[str, Any]) -> None:
        """Send a command to the REPL"""
        if not self.stdin:
            raise RuntimeError("REPL not started")
        
        # Ensure we flush the input
        self.stdin.write(json.dumps(command) + "\n")
        self.stdin.flush()
    
    async def exec(self, code: str, timeout: float = 30.0) -> Dict[str, Any]:
        """Execute Python code in REPL and return result"""
        async with self._lock:
            await self.start()
            
            # Add code to context
            self.context.append(code)
            
            # Send exec command
            command = {
                "type": "exec",
                "code": code,
                "id": f"exec_{int(time.time())}"
            }
            await self.send_command(command)
            
            # Wait for result
            try:
                result = await asyncio.wait_for(self._queue.get(), timeout=timeout)
                return result
            except asyncio.TimeoutError:
                return {
                    "type": "error",
                    "message": f"Execution timed out after {timeout}s",
                    "stdout": "",
                    "stderr": "",
                    "result": None
                }
    
    async def set_context(self, code: str) -> Dict[str, Any]:
        """Add code to REPL's context (executed but not shown)"""
        async with self._lock:
            await self.start()
            
            # Execute code in background
            result = await self.exec(code, timeout=10.0)
            return result
    
    async def get_context(self) -> List[str]:
        """Get current context (executed code)"""
        return self.context.copy()
    
    async def reset(self) -> Dict[str, Any]:
        """Reset REPL state"""
        async with self._lock:
            # Send reset command (custom implementation needed)
            result = await self.exec("", timeout=5.0)  # Simple exit/restart
            
            # Clear context
            self.context.clear()
            
            return {"type": "reset", "message": "REPL reset"}
    
    async def exit(self) -> None:
        """Terminate the REPL process"""
        if self.process:
            # Terminate the process group
            try:
                os.killpg(os.getpgid(self.process.pid), signal.SIGTERM)
            except:
                pass
            self.process.terminate()
            self.process.wait(timeout=5.0)
            self._started = False
    
    def __del__(self):
        try:
            if self._started:
                asyncio.run(self.exit())
        except:
            pass
