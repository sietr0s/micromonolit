# tests/test_repl.py
import pytest
import asyncio
from src.repl import REPLManager

@pytest.mark.asyncio
async def test_repl_start_and_exit():
    repl = REPLManager()
    await repl.start()
    assert repl._started
    await repl.exit()
    assert not repl._started

@pytest.mark.asyncio
async def test_repl_exec_simple():
    repl = REPLManager()
    await repl.start()
    
    result = await repl.exec("1 + 1")
    assert result["type"] == "result"
    assert result["result"] == 2
    
    await repl.exit()

@pytest.mark.asyncio
async def test_repl_exec_function_definition():
    repl = REPLManager()
    await repl.start()
    
    # Define function
    result1 = await repl.exec("def add(a, b): return a + b")
    assert result1["type"] == "result" or result1["type"] == "output"
    
    # Call function
    result2 = await repl.exec("add(5, 3)")
    assert result2["type"] == "result"
    assert result2["result"] == 8
    
    await repl.exit()

@pytest.mark.asyncio
async def test_repl_exec_error():
    repl = REPLManager()
    await repl.start()
    
    result = await repl.exec("print(undefined_variable)")
    assert result["type"] == "error" or "NameError" in str(result.get("stderr", ""))
    
    await repl.exit()

@pytest.mark.asyncio
async def test_repl_context():
    repl = REPLManager()
    await repl.start()
    
    # Set context
    await repl.set_context("x = 10")
    context = await repl.get_context()
    assert len(context) == 1
    
    # Execute code that uses context
    result = await repl.exec("x * 2")
    assert result["result"] == 20
    
    await repl.exit()
