"""Provider factory for LLM selection."""
from app.providers.base import BaseLLMProvider
from app.providers.openai_provider import OpenAIProvider
from app.providers.grok_provider import GrokProvider
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class ProviderFactory:
    """Factory for creating LLM provider instances."""
    
    _providers = {
        "openai": OpenAIProvider,
        "grok": GrokProvider,
        # Add more providers here
        # "anthropic": AnthropicProvider,
    }
    
    @classmethod
    def get_provider(cls, provider_name: str | None = None) -> BaseLLMProvider:
        """
        Get LLM provider instance.
        
        Args:
            provider_name: Provider name (openai, grok, etc.)
                          If None, uses settings.AI_PROVIDER
        
        Returns:
            Provider instance
            
        Raises:
            ValueError: If provider not found or not configured
        """
        provider_name = provider_name or settings.AI_PROVIDER
        
        if provider_name not in cls._providers:
            raise ValueError(
                f"Unknown provider: {provider_name}. "
                f"Available: {list(cls._providers.keys())}"
            )
        
        provider_class = cls._providers[provider_name]
        provider = provider_class()
        
        logger.info(f"Using LLM provider: {provider.name}")
        
        return provider
    
    @classmethod
    async def get_available_provider(cls) -> BaseLLMProvider:
        """
        Get first available provider.
        Useful for fallback scenarios.
        
        Returns:
            First available provider instance
            
        Raises:
            ValueError: If no providers are available
        """
        for provider_name, provider_class in cls._providers.items():
            provider = provider_class()
            if await provider.is_available():
                logger.info(f"Using available provider: {provider.name}")
                return provider
        
        raise ValueError("No LLM providers are configured and available")


# Global provider instance
def get_llm_provider() -> BaseLLMProvider:
    """Get the configured LLM provider."""
    return ProviderFactory.get_provider()
