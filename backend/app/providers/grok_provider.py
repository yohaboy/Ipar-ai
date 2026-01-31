"""Grok (X.AI) LLM provider implementation."""
from typing import List, Dict
from openai import AsyncOpenAI  # Grok uses OpenAI-compatible API
from app.providers.base import BaseLLMProvider
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class GrokProvider(BaseLLMProvider):
    """Grok (X.AI) implementation of LLM provider."""
    
    def __init__(self):
        self.client = AsyncOpenAI(
            api_key=settings.GROK_API_KEY,
            base_url=settings.GROK_BASE_URL
        ) if settings.GROK_API_KEY else None
        self.model = settings.GROK_MODEL
        self.fallback_models = settings.GROK_MODEL_FALLBACKS
    
    async def generate(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.8,
        max_tokens: int = 150,
        top_p: float = 1.0,
        **kwargs
    ) -> str:
        """Generate response using Grok API."""
        if not self.client:
            raise ValueError("Grok client not initialized. Check GROK_API_KEY.")
        
        # Try primary model first, then fallbacks
        models_to_try = [self.model] + self.fallback_models
        
        for model in models_to_try:
            try:
                response = await self.client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    top_p=top_p,
                    **kwargs
                )
                
                generated_text = response.choices[0].message.content
                logger.debug(f"Grok ({model}) generated response: {len(generated_text)} chars")
                
                return generated_text
                
            except Exception as e:
                logger.warning(f"Grok model {model} failed: {e}")
                if model == models_to_try[-1]:
                    # Last model, re-raise
                    logger.error(f"All Grok models failed", exc_info=True)
                    raise
                # Try next model
                continue
    
    async def is_available(self) -> bool:
        """Check if Grok is configured and available."""
        return self.client is not None and bool(settings.GROK_API_KEY)
    
    @property
    def name(self) -> str:
        return "grok"
