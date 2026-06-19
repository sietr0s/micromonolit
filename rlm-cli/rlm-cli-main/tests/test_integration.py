# tests/test_integration.py
import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from pathlib import Path

from src.config import load_config, load_api_credentials
from src.providers import create_provider
from src.rlm_algorithm import RLMAlgorithm
from src.repl import REPLManager
from runtime.runtime import PythonRuntime

@pytest.mark.asyncio
async def test_full_pipeline_integration():
    """
    Integration test for the full RLM pipeline.
    This test mocks external services but verifies the flow.
    """
    
    # 1. Test config loading
    config = load_config()
    assert config.max_iterations == 20
    assert config.max_sub_queries == 50
    
    # 2. Test credentials loading
    credentials = load_api_credentials()
    # Should be empty in test environment (no actual keys)
    assert isinstance(credentials, dict)
    
    # 3. Test provider creation
    provider = create_provider("openai", "dummy-key")
    assert provider.name == "openai"
    
    # 4. Test REPL startup and basic exec
    repl = REPLManager()
    await repl.start()
    result = await repl.exec("1 + 1")
    assert result["type"] == "result"
    assert result["result"] == "2"
    await repl.exit()
    
    # 5. Test runtime startup
    repl2 = REPLManager()
    runtime = PythonRuntime(repl2)
    await runtime.start()
    
    # Define a variable
    await runtime.define_var("x", 10)
    val = await runtime.get_var("x")
    assert val == 10
    
    # Execute code
    result = await runtime.exec("x * 2")
    assert result["type"] == "result"
    await runtime.exit()
    
    # 6. Test RLM algorithm with mocked provider
    mock_provider = MagicMock()
    mock_provider.complete = AsyncMock(return_value="<FINAL>Test answer</FINAL>")
    
    repl3 = REPLManager()
    runtime3 = PythonRuntime(repl3)
    
    config_dict = {
        "max_iterations": 1,
        "max_sub_queries": 5,
        "truncate_len": 1000
    }
    
    algorithm = RLMAlgorithm(mock_provider, runtime3, config_dict)
    result = await algorithm.solve("Test problem")
    
    assert "final" in result
    assert result["final"] == "Test answer"
    
    await runtime3.exit()

@pytest.mark.asyncio
async def test_repl_multiple_executions():
    """Test multiple sequential executions in REPL"""
    repl = REPLManager()
    await repl.start()
    
    # Define function
    await repl.exec("def add(a, b): return a + b")
    
    # Call it
    result1 = await repl.exec("add(5, 3)")
    assert result1["result"] == "8"
    
    # Call again
    result2 = await repl.exec("add(10, 20)")
    assert result2["result"] == "30"
    
    await repl.exit()
