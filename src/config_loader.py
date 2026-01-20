import os
import yaml
from typing import Dict, Any, Optional
from pathlib import Path
from dotenv import load_dotenv
from pydantic import BaseModel, Field


class LLMConfig(BaseModel):
    """LLM configuration model."""
    provider: str = "openai"
    model: str = "gpt-4o"
    temperature: float = 0.1
    max_tokens: int = 4000
    openai: Dict[str, Any] = Field(default_factory=dict)
    anthropic: Dict[str, Any] = Field(default_factory=dict)
    azure: Dict[str, Any] = Field(default_factory=dict)
    ollama: Dict[str, Any] = Field(default_factory=dict)


class VisionLLMConfig(BaseModel):
    """Vision LLM configuration model."""
    provider: str = "openai"
    model: str = "gpt-4o"
    temperature: float = 0.0
    max_tokens: int = 2000


class AgentConfig(BaseModel):
    """Individual agent configuration."""
    name: str
    system_message: str
    max_consecutive_auto_reply: int = 3


class VideoConfig(BaseModel):
    """Video processing configuration."""
    frame_extraction: Dict[str, Any] = Field(default_factory=dict)
    analysis: Dict[str, Any] = Field(default_factory=dict)


class PathsConfig(BaseModel):
    """Paths configuration."""
    input_dir: str = "data/inputs"
    output_dir: str = "data/outputs"
    temp_dir: str = "data/temp"
    planning_log: str = "agent_inner_logs.json"
    test_output: str = "test_result.xml"
    video_pattern: str = "*.webm"


class ReportConfig(BaseModel):
    """Report generation configuration."""
    format: str = "markdown"
    include_screenshots: bool = True
    include_timestamps: bool = True
    detail_level: str = "detailed"


class LoggingConfig(BaseModel):
    """Logging configuration."""
    level: str = "INFO"
    file: str = "logs/analysis.log"
    console: bool = True


class Config(BaseModel):
    """Main configuration model."""
    llm: LLMConfig
    vision_llm: VisionLLMConfig
    agents: Dict[str, AgentConfig]
    video: VideoConfig
    paths: PathsConfig
    report: ReportConfig
    logging: LoggingConfig


class ConfigLoader:
    """Configuration loader with environment variable support."""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize configuration loader.
        
        Args:
            config_path: Path to config.yaml file. If None, uses default location.
        """
        # Load environment variables
        load_dotenv()
        
        # Determine config path
        if config_path is None:
            base_dir = Path(__file__).parent.parent
            config_path = base_dir / "config" / "config.yaml"
        
        self.config_path = Path(config_path)
        self._config: Optional[Config] = None
    
    def load(self) -> Config:
        """Load and parse configuration file."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {self.config_path}")
        
        with open(self.config_path, 'r') as f:
            config_dict = yaml.safe_load(f)
        
        # Parse with Pydantic
        self._config = Config(**config_dict)
        return self._config
    
    @property
    def config(self) -> Config:
        """Get loaded configuration."""
        if self._config is None:
            self.load()
        return self._config
    
    def get_api_key(self, provider: str) -> str:
        """
        Get API key for specified provider from environment.
        
        Args:
            provider: LLM provider name (openai, anthropic, azure, etc.)
        
        Returns:
            API key from environment variable
        
        Raises:
            ValueError: If API key not found in environment
        """
        provider_config = getattr(self.config.llm, provider, {})
        env_var = provider_config.get('api_key_env', f"{provider.upper()}_API_KEY")
        
        api_key = os.getenv(env_var)
        if not api_key:
            raise ValueError(
                f"API key not found. Please set {env_var} in your .env file"
            )
        
        return api_key
    
    def get_llm_config(self) -> Dict[str, Any]:
        """Get LLM configuration for AutoGen."""
        provider = self.config.llm.provider
        
        config = {
            "model": self.config.llm.model,
            "temperature": self.config.llm.temperature,
            "max_tokens": self.config.llm.max_tokens,
        }
        
        # Add provider-specific configuration
        if provider == "openai":
            config["api_key"] = self.get_api_key("openai")
            if base_url := self.config.llm.openai.get("base_url"):
                config["base_url"] = base_url
        
        elif provider == "anthropic":
            config["api_key"] = self.get_api_key("anthropic")
            config["model"] = self.config.llm.anthropic.get("model", "claude-3-5-sonnet-20241022")
        
        elif provider == "azure":
            config["api_key"] = self.get_api_key("azure")
            endpoint_env = self.config.llm.azure.get("endpoint_env", "AZURE_OPENAI_ENDPOINT")
            config["base_url"] = os.getenv(endpoint_env)
            config["api_type"] = "azure"
            config["api_version"] = "2024-02-15-preview"
        
        return config
    
    def get_vision_llm_config(self) -> Dict[str, Any]:
        """Get vision LLM configuration."""
        provider = self.config.vision_llm.provider
        
        config = {
            "model": self.config.vision_llm.model,
            "temperature": self.config.vision_llm.temperature,
            "max_tokens": self.config.vision_llm.max_tokens,
        }
        
        if provider == "openai":
            config["api_key"] = self.get_api_key("openai")
        
        return config


# Global config instance
_config_loader: Optional[ConfigLoader] = None


def get_config() -> Config:
    """Get global configuration instance."""
    global _config_loader
    if _config_loader is None:
        _config_loader = ConfigLoader()
    return _config_loader.config


def get_config_loader() -> ConfigLoader:
    """Get global configuration loader instance."""
    global _config_loader
    if _config_loader is None:
        _config_loader = ConfigLoader()
    return _config_loader
