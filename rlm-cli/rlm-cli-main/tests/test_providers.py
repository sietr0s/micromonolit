# tests/test_providers.py
import pytest
from src.providers import create_provider, CustomOpenAICompatibleProvider

def test_custom_provider():
    provider = CustomOpenAICompatibleProvider("dummy-key", "https://custom.com/v1", "my-provider")
    assert provider.name == "my-provider"

def test_create_provider_factory():
    provider = create_provider("openai", "dummy-key")
    assert isinstance(provider, provider.__class__)
    
    provider = create_provider("anthropic", "dummy-key")
    assert isinstance(provider, provider.__class__)
    
    provider = create_provider("google", "dummy-key")
    assert isinstance(provider, provider.__class__)
    
    provider = create_provider("custom", "dummy-key", base_url="https://custom.com/v1")
    assert isinstance(provider, CustomOpenAICompatibleProvider)
    assert provider.name == "custom"

def test_create_provider_unknown():
    with pytest.raises(ValueError):
        create_provider("unknown", "dummy-key")
