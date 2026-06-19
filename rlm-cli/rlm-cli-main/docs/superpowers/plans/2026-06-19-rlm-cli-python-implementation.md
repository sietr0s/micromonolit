# rlm-cli Python Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create a minimal Python version of rlm-cli that implements the RLM algorithm (Algorithm 1 from arXiv:2512.24601) with support for custom API endpoints via configuration file, without sandbox or interactive mode.

**Architecture:** 
- CLI built with Typer (click-like)
- Python REPL subprocess manager with JSON protocol
- Abstract LLM providers (OpenAI, Anthropic, Google, custom OpenAI-compatible)
- Configuration via Pydantic models
- Minimal dependencies: aiohttp, pydantic, typer

---

## Task 1: Project Setup

**Goal:** Initialize Python package with dependencies and basic structure.

**Files:**
- Create: `pyproject.toml`
- Create: `src/__init__.py`
- Create: `.env.example`

- [ ] **Step 1:** Create pyproject.toml with core dependencies

```toml
[build-system]
requires = ["setuptools>=61.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "rlm-cli"
version = "0.1.0"
description = "Recursive Language Models CLI (Python port)"
readme = "README.md"
requires-python = ">=3.10"
license = {text = "MIT"}
authors = [{name = "Vipul Maheshwari"}, {name = "Port to Python"}]
keywords = ["rlm", "llm", "cli", "ai", "long-context"]
classifiers = [
    "Development Status :: 3 - Alpha",
    "Intended Audience :: Developers",
    "Topic :: Scientific/Engineering :: Artificial Intelligence",
]

[project.dependencies]
aiohttp = ">=3.9.0"
pydantic = ">=2.5.0"
typer = ">=0.9.0"
requests = ">=2.31.0"

[project.scripts]
rlm = "src.cli:main"

[tool.setuptools]
package-dir = {"" = "src"}
```

- [ ] **Step 2:** Create basic package structure

```bash
mkdir -p src tests runtime
touch src/__init__.py
```

- [ ] **Step 3:** Create .env.example

```bash
# API Keys
ANTHROPIC_API_KEY=
OPENAI_API_KEY=
GEMINI_API_KEY=
OPENROUTER_API_KEY=

# Custom provider (example)
MY_CUSTOM_API_KEY=
```

- [ ] **Step 4:** Install dependencies

```bash
pip install -e .
```

**Expected:** All dependencies installed, `rlm` command available.

---

## Task 2: Data Models and Configuration

**Goal:** Define Pydantic models for configuration and implement config loader.

**Files:**
- Create: `src/models.py`
- Create: `src/config.py`

- [ ] **Step 1:** Create Pydantic models

```python
# src/models.py
from pydantic import BaseModel
from typing import List, Optional

class ModelConfig(BaseModel):
    """Configuration for a custom LLM model provider"""
    id: str
    name: str
    provider: str
    base_url: Optional[str] = None
    context_window: int
    max_tokens: int
    cost_input: float = 0.0
    cost_output: float = 0.0

class Config(BaseModel):
    """Main RLM configuration"""
    max_iterations: int = 20
    max_sub_queries: int = 50
    truncate_len: int = 5000
    metadata_preview_lines: int = 20
    sub_model: Optional[str] = None
    custom_providers: List[ModelConfig] = []
    
    @property
    def max_depth(self) -> int:
        """Fixed at 1 for current implementation"""
        return 1
```

- [ ] **Step 2:** Implement config loader

```python
# src/config.py
import yaml
import json
import os
from pathlib import Path
from typing import Optional
from .models import Config, ModelConfig
import logging

logger = logging.getLogger(__name__)

def load_config(config_path: Optional[Path] = None) -> Config:
    """
    Load configuration from rlm_config.yaml.
    Falls back to default values if file not found.
    """
    if config_path is None:
        # Look for config in current directory or parent
        possible_paths = [
            Path.cwd() / "rlm_config.yaml",
            Path.home() / ".rlm" / "config.yaml",
            Path(__file__).parent.parent / "rlm_config.yaml",
        ]
        for p in possible_paths:
            if p.exists():
                config_path = p
                break
    
    if config_path and config_path.exists():
        logger.info(f"Loading config from {config_path}")
        with open(config_path, 'r') as f:
            config_dict = yaml.safe_load(f)
        return Config(**config_dict)
    
    # Return default config
    logger.warning("No config file found, using defaults")
    return Config()

def load_api_credentials() -> dict:
    """
    Load API keys from environment variables and ~/.rlm/credentials.
    Returns dict with provider names and their API keys.
    """
    credentials = {}
    
    # Environment variables (highest priority)
    env_vars = [
        'ANTHROPIC_API_KEY',
        'OPENAI_API_KEY',
        'GEMINI_API_KEY',
        'OPENROUTER_API_KEY',
    ]
    for var in env_vars:
        if var in os.environ:
            credentials[var.split('_')[0].lower()] = os.environ[var]
    
    # ~/.rlm/credentials file
    credentials_path = Path.home() / '.rlm' / 'credentials'
    if credentials_path.exists():
        try:
            import dotenv
            dotenv.load_dotenv(credentials_path)
            for var in env_vars:
                if var in os.environ:
                    credentials[var.split('_')[0].lower()] = os.environ[var]
        except ImportError:
            # Fallback: parse .env manually
            with open(credentials_path, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        if '=' in line:
                            key, value = line.split('=', 1)
                            if key in env_vars:
                                credentials[key.split('_')[0].lower()] = value
    
    return credentials
```

- [ ] **Step 3:** Add logging setup

```python
# src/logger.py (new file)
import logging

def setup_logging(level: str = "WARNING"):
    logger = logging.getLogger("rlm")
    handler = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(getattr(logging, level))
    return logger
```

- [ ] **Step 4:** Test config loading

```python
# tests/test_config.py
import pytest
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
```

**Expected:** Config loading works with defaults and from file.

---

## Task 3: LLM Providers Abstraction

**Goal:** Create provider abstractions and implement OpenAI, Anthropic, Google, and custom providers.

**Files:**
- Create: `src/providers.py`
- Create: `tests/test_providers.py`

- [ ] **Step 1:** Define provider base class

```python
# src/providers.py
from abc import ABC, abstractmethod
from typing import Optional, AsyncIterator, Dict, Any
import aiohttp
import asyncio
import json

class LLMProvider(ABC):
    """Base interface for all LLM providers"""
    
    @abstractmethod
    async def complete(self, model: str, prompt: str, system: Optional[str] = None) -> str:
        """Generate a completion for the given prompt"""
        pass
    
    @abstractmethod
    async def stream(self, model: str, prompt: str) -> AsyncIterator[str]:
        """Stream completions token by token"""
        pass
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name (e.g., 'openai', 'anthropic')"""
        pass
```

- [ ] **Step 2:** Implement OpenAI provider

```python
class OpenAIProvider(LLMProvider):
    name = "openai"
    
    def __init__(self, api_key: str, base_url: Optional[str] = None):
        self.api_key = api_key
        self.base_url = base_url or "https://api.openai.com/v1"
    
    async def complete(self, model: str, prompt: str, system: Optional[str] = None) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": model,
            "messages": [
                {"role": "system", "content": system} if system else None,
                {"role": "user", "content": prompt}
            ] if system else [{"role": "user", "content": prompt}],
            "max_tokens": 4096,
            "temperature": 0.7
        }
        
        # Remove None from messages
        data["messages"] = [m for m in data["messages"] if m]
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=data
            ) as response:
                response.raise_for_status()
                result = await response.json()
                return result["choices"][0]["message"]["content"]
    
    async def stream(self, model: str, prompt: str) -> AsyncIterator[str]:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": True,
            "max_tokens": 4096
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=data
            ) as response:
                response.raise_for_status()
                async for line in response.content:
                    if line:
                        chunk = line.decode('utf-8')
                        if chunk.strip() == "data: [DONE]":
                            break
                        if chunk.startswith("data: "):
                            try:
                                data = json.loads(chunk[6:])
                                content = data.get("choices", [{}])[0].get("delta", {}).get("content", "")
                                if content:
                                    yield content
                            except:
                                continue
```

- [ ] **Step 3:** Implement Anthropic provider

```python
class AnthropicProvider(LLMProvider):
    name = "anthropic"
    
    def __init__(self, api_key: str):
        self.api_key = api_key
    
    async def complete(self, model: str, prompt: str, system: Optional[str] = None) -> str:
        headers = {
            "x-api-key": self.api_key,
            "content-type": "application/json",
            "anthropic-version": "2023-06-01"
        }
        
        data = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 4096
        }
        
        if system:
            data["system"] = system
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://api.anthropic.com/v1/messages",
                headers=headers,
                json=data
            ) as response:
                response.raise_for_status()
                result = await response.json()
                return result["content"][0]["text"]
    
    async def stream(self, model: str, prompt: str) -> AsyncIterator[str]:
        headers = {
            "x-api-key": self.api_key,
            "content-type": "application/json",
            "anthropic-version": "2023-06-01"
        }
        
        data = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 4096,
            "stream": True
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://api.anthropic.com/v1/messages",
                headers=headers,
                json=data
            ) as response:
                response.raise_for_status()
                async for line in response.content:
                    if line:
                        chunk = line.decode('utf-8')
                        if chunk.strip() == "data: [DONE]":
                            break
                        if chunk.startswith("data: "):
                            try:
                                data = json.loads(chunk[6:])
                                if data.get("type") == "content_block_delta":
                                    yield data["delta"]["text"]
                            except:
                                continue
```

- [ ] **Step 4:** Implement Google provider

```python
class GoogleProvider(LLMProvider):
    name = "google"
    
    def __init__(self, api_key: str):
        self.api_key = api_key
    
    async def complete(self, model: str, prompt: str, system: Optional[str] = None) -> str:
        headers = {
            "x-goog-api-key": self.api_key
        }
        
        data = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "maxOutputTokens": 4096,
                "temperature": 0.7
            }
        }
        
        if system:
            data["systemInstruction"] = {"parts": [{"text": system}]}
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                headers=headers,
                json=data
            ) as response:
                response.raise_for_status()
                result = await response.json()
                return result["candidates"][0]["content"]["parts"][0]["text"]
    
    async def stream(self, model: str, prompt: str) -> AsyncIterator[str]:
        headers = {
            "x-goog-api-key": self.api_key
        }
        
        data = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "maxOutputTokens": 4096,
                "temperature": 0.7
            },
            "stream": True
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:streamGenerateContent",
                headers=headers,
                json=data
            ) as response:
                response.raise_for_status()
                async for line in response.content:
                    if line:
                        chunk = line.decode('utf-8')
                        if chunk.strip() == "data: [DONE]":
                            break
                        if chunk.startswith("data: "):
                            try:
                                data = json.loads(chunk[6:])
                                yield data["candidates"][0]["content"]["parts"][0]["text"]
                            except:
                                continue
```

- [ ] **Step 5:** Implement Custom OpenAI-compatible provider

```python
class CustomOpenAICompatibleProvider(OpenAIProvider):
    """Provider for any OpenAI-compatible API endpoint"""
    
    def __init__(self, api_key: str, base_url: str, provider_name: str = "custom"):
        super().__init__(api_key, base_url)
        self._name = provider_name
    
    @property
    def name(self) -> str:
        return self._name
```

- [ ] **Step 6:** Provider factory

```python
def create_provider(provider_name: str, api_key: str, **kwargs) -> LLMProvider:
    """
    Factory function to create provider instances based on configuration.
    Supports: openai, anthropic, google, custom (OpenAI-compatible)
    """
    providers = {
        "openai": OpenAIProvider,
        "anthropic": AnthropicProvider,
        "google": GoogleProvider,
        "gemini": GoogleProvider,  # alias
    }
    
    if provider_name in providers:
        return providers[provider_name](api_key)
    
    # For custom providers, assume OpenAI-compatible
    base_url = kwargs.get("base_url")
    if base_url:
        return CustomOpenAICompatibleProvider(api_key, base_url, provider_name)
    
    raise ValueError(f"Unknown provider: {provider_name}")
```

- [ ] **Step 7:** Test providers (mocked)

```python
# tests/test_providers.py
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from src.providers import create_provider, OpenAIProvider

@pytest.mark.asyncio
async def test_openai_provider():
    mock_response = AsyncMock()
    mock_response.json.return_value = AsyncMock(
        **{"choices": [{"message": {"content": "Hello"}}]}
    )
    mock_response.raise_for_status = MagicMock()
    
    with patch('aiohttp.ClientSession.post', return_value=mock_response):
        provider = OpenAIProvider("dummy-key")
        result = await provider.complete("gpt-4", "test")
        assert result == "Hello"

@pytest.mark.asyncio
async def test_anthropic_provider():
    mock_response = AsyncMock()
    mock_response.json.return_value = AsyncMock(
        **{"content": [{"text": "Hello from Claude"}]}
    )
    mock_response.raise_for_status = MagicMock()
    
    with patch('aiohttp.ClientSession.post', return_value=mock_response):
        provider = AnthropicProvider("dummy-key")
        result = await provider.complete("claude-sonnet-4", "test")
        assert result == "Hello from Claude"

@pytest.mark.asyncio
async def test_google_provider():
    mock_response = AsyncMock()
    mock_response.json.return_value = AsyncMock(
        **{"candidates": [{"content": {"parts": [{"text": "Hello from Gemini"}]}}]}
    )
    mock_response.raise_for_status = MagicMock()
    
    with patch('aiohttp.ClientSession.post', return_value=mock_response):
        provider = GoogleProvider("dummy-key")
        result = await provider.complete("gemini-2.5-flash", "test")
        assert result == "Hello from Gemini"

def test_custom_provider():
    provider = CustomOpenAICompatibleProvider("dummy-key", "https://custom.com/v1", "my-provider")
    assert provider.name == "my-provider"
```

- [ ] **Step 8:** Run tests

```bash
pytest tests/test_providers.py -v
```

**Expected:** All tests pass.

- [ ] **Step 9:** Commit Task 3

```bash
git add src/providers.py tests/test_providers.py
git commit -m "feat: implement LLM provider abstractions (OpenAI, Anthropic, Google, custom)"
```

---