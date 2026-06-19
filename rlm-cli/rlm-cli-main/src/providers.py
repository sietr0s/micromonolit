# src/providers.py
from abc import ABC, abstractmethod
from typing import Optional, AsyncIterator, Dict, Any
import aiohttp
import asyncio
import json
import logging

logger = logging.getLogger(__name__)

class LLMProvider(ABC):
    """Base interface for all LLM providers"""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name (e.g., 'openai', 'anthropic')"""
        pass
    
    @abstractmethod
    async def complete(self, model: str, prompt: str, system: Optional[str] = None) -> str:
        """Generate a completion for the given prompt"""
        pass
    
    @abstractmethod
    async def stream(self, model: str, prompt: str) -> AsyncIterator[str]:
        """Stream completions token by token"""
        pass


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
        
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        
        data = {
            "model": model,
            "messages": messages,
            "max_tokens": 4096,
            "temperature": 0.7
        }
        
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
        
        messages = [{"role": "user", "content": prompt}]
        
        data = {
            "model": model,
            "messages": messages,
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
                            except json.JSONDecodeError:
                                continue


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
                            except json.JSONDecodeError:
                                continue


class GoogleProvider(LLMProvider):
    name = "google"
    
    def __init__(self, api_key: str):
        self.api_key = api_key
    
    async def complete(self, model: str, prompt: str, system: Optional[str] = None) -> str:
        headers = {
            "x-goog-api-key": self.api_key
        }
        
        parts = [{"text": prompt}]
        if system:
            parts.insert(0, {"text": system})
        
        data = {
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {
                "maxOutputTokens": 4096,
                "temperature": 0.7
            }
        }
        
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
                            except (json.JSONDecodeError, KeyError):
                                continue


class CustomOpenAICompatibleProvider(OpenAIProvider):
    """Provider for any OpenAI-compatible API endpoint"""
    
    def __init__(self, api_key: str, base_url: str, provider_name: str = "custom"):
        super().__init__(api_key, base_url)
        self._name = provider_name
    
    @property
    def name(self) -> str:
        return self._name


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
