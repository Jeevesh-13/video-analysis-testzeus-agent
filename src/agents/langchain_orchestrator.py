from typing import Dict, Any, Optional
from pathlib import Path
import json, base64

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI

from src.utils.logger import get_logger
from src.utils import prompts

logger = get_logger()


class LangChainAgentOrchestrator:
    """
    LangChain-based agent orchestrator that supports all LLM providers.
    Replaces AutoGen for better provider compatibility.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize LangChain orchestrator.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.provider = config.llm.provider.lower()
        
        # Initialize LLM based on provider
        self.llm = self._create_llm(
            provider=self.provider,
            model=config.llm.model,
            temperature=config.llm.temperature,
            max_tokens=config.llm.max_tokens,
            api_key=self._get_api_key(self.provider)
        )
        
        # Initialize vision LLM
        self.vision_llm = self._create_llm(
            provider=config.vision_llm.provider.lower(),
            model=config.vision_llm.model,
            temperature=config.vision_llm.temperature,
            max_tokens=config.vision_llm.max_tokens,
            api_key=self._get_api_key(config.vision_llm.provider.lower())
        )
        
        logger.info(f"✅ LangChain orchestrator initialized with {self.provider}")
    
    def _get_api_key(self, provider: str) -> str:
        """Get API key for provider from environment."""
        from src.utils.env_utils import get_api_key_for_provider
        
        api_key = get_api_key_for_provider(provider)
        if not api_key and provider not in ["ollama"]:
            raise ValueError(f"API key not found for provider: {provider}")
        
        return api_key
    
    def _create_llm(
        self,
        provider: str,
        model: str,
        temperature: float,
        max_tokens: int,
        api_key: Optional[str] = None
    ):
        """
        Create LangChain LLM instance based on provider.
        
        Args:
            provider: Provider name (openai, anthropic, gemini, ollama)
            model: Model name
            temperature: Temperature setting
            max_tokens: Max tokens
            api_key: API key
        
        Returns:
            LangChain LLM instance
        """
        if provider == "openai":
            return ChatOpenAI(
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                api_key=api_key
            )
        
        elif provider == "anthropic":
            return ChatAnthropic(
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                api_key=api_key
            )
        
        elif provider == "gemini":
            return ChatGoogleGenerativeAI(
                model=model,
                temperature=temperature,
                max_output_tokens=max_tokens,
                google_api_key=api_key
            )
        
        elif provider == "ollama":
            from langchain_community.llms import Ollama
            return Ollama(
                model=model,
                temperature=temperature
            )
        
        else:
            raise ValueError(f"Unsupported provider: {provider}")
    
    def generate_report(
        self,
        planning_data: Dict[str, Any],
        deviation_data: Dict[str, Any],
        test_output: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Generate deviation report using LangChain.
        
        Args:
            planning_data: Planning analysis data
            deviation_data: Deviation analysis data
            test_output: Test output data (optional)
        
        Returns:
            Generated markdown report
        """
        logger.info("📝 Generating report with LangChain...")
        
        # Create prompt
        prompt_text = prompts.create_report_generation_prompt(
            planning_data,
            deviation_data,
            test_output
        )
        
        # Create messages
        messages = [
            SystemMessage(content=prompts.SYSTEM_MESSAGE_REPORT_GENERATOR),
            HumanMessage(content=prompt_text)
        ]
        
        try:
            # Generate report
            response = self.llm.invoke(messages)
            report = response.content
            
            logger.info("✅ Report generated successfully")
            return report
        
        except Exception as e:
            logger.error(f"Failed to generate report: {e}")
            return f"""# Report Generation Failed

**Error:** {str(e)}

**Planning Data:**
```json
{json.dumps(planning_data, indent=2, default=str)}
```

**Deviation Data:**
```json
{json.dumps(deviation_data, indent=2, default=str)}
```

Please check your LLM configuration and API key.
"""
    
    def analyze_with_vision(
        self,
        prompt: str,
        image_path: Optional[Path] = None
    ) -> str:
        """
        Analyze with vision LLM.
        
        Args:
            prompt: Analysis prompt
            image_path: Optional image path for vision analysis
        
        Returns:
            Analysis result
        """
        if image_path and self.provider == "gemini":
            # Gemini supports vision natively
            # Read and encode image
            with open(image_path, "rb") as img_file:
                image_data = base64.b64encode(img_file.read()).decode("utf-8")
            
            message = HumanMessage(
                content=[
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{image_data}"
                        }
                    }
                ]
            )
            
            response = self.vision_llm.invoke([message])
            return response.content
        
        else:
            # Text-only analysis
            messages = [HumanMessage(content=prompt)]
            response = self.vision_llm.invoke(messages)
            return response.content
