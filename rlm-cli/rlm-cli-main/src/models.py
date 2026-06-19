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
