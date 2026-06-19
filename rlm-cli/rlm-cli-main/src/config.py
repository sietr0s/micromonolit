# src/config.py
import yaml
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
            from dotenv import load_dotenv
            load_dotenv(credentials_path, override=True)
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
