# tests/test_rlm_algorithm.py
import pytest
from unittest.mock import AsyncMock, MagicMock
from src.rlm_algorithm import RLMAlgorithm

@pytest.mark.asyncio
async def test_rlm_algorithm_basic():
    # Mock provider
    mock_provider = MagicMock()
    mock_provider.complete = AsyncMock(return_value="No sub-queries generated")
    
    # Mock runtime
    mock_runtime = MagicMock()
    mock_runtime.start = AsyncMock()
    mock_runtime.exec = AsyncMock(return_value={"type": "result", "result": ""})
    mock_runtime.define_var = AsyncMock()
    mock_runtime.exit = AsyncMock()
    mock_runtime.final_output = AsyncMock(return_value={"final": "answer"})
    
    # Mock repl
    mock_repl = MagicMock()
    mock_repl.get_context = AsyncMock(return_value=[])
    mock_runtime.repl = mock_repl
    
    config = {
        "max_iterations": 3,
        "max_sub_queries": 5,
        "truncate_len": 1000
    }
    
    algorithm = RLMAlgorithm(mock_provider, mock_runtime, config)
    result = await algorithm.solve("Test problem")
    
    assert result["final"] == "answer"
    mock_provider.complete.assert_called()
