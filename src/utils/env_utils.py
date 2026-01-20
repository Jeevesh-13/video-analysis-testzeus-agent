"""Environment variable management utilities."""
import os
from typing import Optional
from dotenv import load_dotenv
from src.utils.constants import (
    ENV_OPENAI_API_KEY,
    ENV_ANTHROPIC_API_KEY,
    ENV_AZURE_OPENAI_API_KEY,
    ENV_AZURE_OPENAI_ENDPOINT,
    ENV_GEMINI_API_KEY,
    ENV_LOG_LEVEL,
    DEFAULT_LOG_LEVEL
)

# Load environment variables from .env file
load_dotenv()


def get_env_var(name: str, default: Optional[str] = None, required: bool = False) -> Optional[str]:
    """
    Get environment variable value.
    
    Args:
        name: Environment variable name
        default: Default value if not found
        required: If True, raises ValueError if not found
    
    Returns:
        Environment variable value or default
    
    Raises:
        ValueError: If required=True and variable not found
    """
    value = os.getenv(name, default)
    
    if required and value is None:
        raise ValueError(f"Required environment variable '{name}' not found")
    
    return value


def get_openai_api_key(required: bool = False) -> Optional[str]:
    """Get OpenAI API key from environment."""
    return get_env_var(ENV_OPENAI_API_KEY, required=required)


def get_anthropic_api_key(required: bool = False) -> Optional[str]:
    """Get Anthropic API key from environment."""
    return get_env_var(ENV_ANTHROPIC_API_KEY, required=required)


def get_azure_openai_api_key(required: bool = False) -> Optional[str]:
    """Get Azure OpenAI API key from environment."""
    return get_env_var(ENV_AZURE_OPENAI_API_KEY, required=required)


def get_azure_openai_endpoint(required: bool = False) -> Optional[str]:
    """Get Azure OpenAI endpoint from environment."""
    return get_env_var(ENV_AZURE_OPENAI_ENDPOINT, required=required)


def get_gemini_api_key(required: bool = False) -> Optional[str]:
    """Get Gemini API key from environment."""
    return get_env_var(ENV_GEMINI_API_KEY, required=required)


def get_log_level() -> str:
    """Get log level from environment."""
    return get_env_var(ENV_LOG_LEVEL, default=DEFAULT_LOG_LEVEL)


def get_api_key_for_provider(provider: str) -> Optional[str]:
    """
    Get API key for a specific LLM provider.
    
    Args:
        provider: Provider name (openai, anthropic, gemini, azure)
    
    Returns:
        API key or None
    """
    provider_lower = provider.lower()
    
    if provider_lower == "openai":
        return get_openai_api_key()
    elif provider_lower == "anthropic":
        return get_anthropic_api_key()
    elif provider_lower == "gemini":
        return get_gemini_api_key()
    elif provider_lower == "azure":
        return get_azure_openai_api_key()
    elif provider_lower == "ollama":
        return "ollama"  # Ollama doesn't need real API key
    
    return None


def validate_required_env_vars(provider: str) -> bool:
    """
    Validate that required environment variables are set for a provider.
    
    Args:
        provider: Provider name
    
    Returns:
        True if all required vars are set
    
    Raises:
        ValueError: If required variables are missing
    """
    provider_lower = provider.lower()
    
    if provider_lower == "openai":
        get_openai_api_key(required=True)
    elif provider_lower == "anthropic":
        get_anthropic_api_key(required=True)
    elif provider_lower == "gemini":
        get_gemini_api_key(required=True)
    elif provider_lower == "azure":
        get_azure_openai_api_key(required=True)
        get_azure_openai_endpoint(required=True)
    # Ollama doesn't require API key
    
    return True
