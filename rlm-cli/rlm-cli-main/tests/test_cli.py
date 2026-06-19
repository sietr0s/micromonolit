# tests/test_cli.py
import pytest
from typer import Typer
from typer.testing import CliRunner

runner = CliRunner()

@pytest.fixture
def app():
    from src.cli import app
    return app

def test_cli_help(app):
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "Run RLM algorithm" in result.output
    assert "Start interactive RLM session" in result.output
    assert "Run benchmark" in result.output
