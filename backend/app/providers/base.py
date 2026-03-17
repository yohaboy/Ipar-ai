from abc import ABC, abstractmethod
from typing import List, Dict, Any


class BaseLLMProvider(ABC):
    """
    Abstract base class for LLM providers.
    Allows easy swapping between OpenAI, Anthropic, Grok, etc.
    """
    
    @abstractmethod
    async def generate(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.8,
        max_tokens: int = 150,
        top_p: float = 1.0,
        **kwargs
    ) -> str:
        pass
    
    @abstractmethod
    async def is_available(self) -> bool:
        """
        Check if the provider is available and configured.
        """
        pass
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name for logging and debugging."""
        pass
