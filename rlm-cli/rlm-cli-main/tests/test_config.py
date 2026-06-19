# tests/test_config.py
import pytest
from pathlib import Path
from src.config import load_config, load_api_credentials
from src.models import Config

def test_config_defaults():
    config = load_config(Path("/nonexistent.yaml"))
    assert config.max_iterations == 20
    assert config.max_sub_queries == 50

def test_config_loads_from_file(tmp_path):
    config_file = tmp_path / "config.yaml"
    config_file.write_text("max_iterations: 15\nmax_sub_queries: 30")
    config = load_config(config_file)
    assert config.max_iterations == 15
    assert config.max_sub_queries == 30

def test_config_loads_with_custom_providers(tmp_path):
    config_content = """
max_iterations: 25
custom_providers:
  - id: "my-model"
    name: "My Model"
    provider: "custom"
    base_url: "https://custom.com/v1"
    context_window: 128000
    max_tokens: 4096
"""
    config_file = tmp_path / "config.yaml"
    config_file.write_text(config_content)
    config = load_config(config_file)
    assert len(config.custom_providers) == 1
    assert config.custom_providers[0].id == "my-model"
    assert config.custom_providers[0].base_url == "https://custom.com/v1"
