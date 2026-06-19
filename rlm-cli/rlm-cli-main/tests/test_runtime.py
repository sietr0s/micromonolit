# tests/test_runtime.py
import pytest
from runtime.runtime import PythonRuntime
from unittest.mock import AsyncMock, MagicMock

@pytest.mark.asyncio
async def test_runtime_basic():
    mock_repl = MagicMock()
    mock_repl.start = AsyncMock()
    mock_repl.set_context = AsyncMock()
    mock_repl.exec = AsyncMock(return_value={"type": "result", "result": "42"})
    mock_repl.get_context = AsyncMock(return_value=[])
    mock_repl.exit = AsyncMock()
    
    runtime = PythonRuntime(mock_repl)
    await runtime.start()
    
    # Test exec
    result = await runtime.exec("2 + 2")
    assert result["result"] == "42"  # REPL returns string representation
    
    # Test define_var
    await runtime.define_var("x", 10)
    assert runtime.context_vars["x"] == 10
    
    # Test get_var
    val = await runtime.get_var("x")
    assert val == 10
    
    await runtime.exit()
