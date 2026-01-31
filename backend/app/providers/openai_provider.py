"""OpenAI LLM provider implementation."""
from typing import List, Dict
from openai import AsyncOpenAI
from app.providers.base import BaseLLMProvider
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class OpenAIProvider(BaseLLMProvider):
    """OpenAI implementation of LLM provider."""
    
    def __init__(self):
        self.client = AsyncOpenAI(
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL
        ) if settings.OPENAI_API_KEY else None
        self.model = settings.OPENAI_MODEL
    
    async def generate(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.8,
        max_tokens: int = 150,
        top_p: float = 1.0,
        **kwargs
    ) -> str:
        """Generate response using OpenAI API."""
        if not self.client:
            raise ValueError("OpenAI client not initialized. Check OPENAI_API_KEY.")
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                top_p=top_p,
                **kwargs
            )
            
            generated_text = response.choices[0].message.content
            logger.debug(f"OpenAI generated response: {len(generated_text)} chars")
            
            return generated_text
            
        except Exception as e:
            logger.error(f"OpenAI generation failed: {e}", exc_info=True)
            raise
    
    async def is_available(self) -> bool:
        """Check if OpenAI is configured and available."""
        return self.client is not None and bool(settings.OPENAI_API_KEY)
    
    @property
    def name(self) -> str:
        return "openai"
