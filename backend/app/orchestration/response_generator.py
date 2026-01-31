"""Response generator - generates AI responses using LLM providers."""
from typing import List, Dict
from app.providers import get_llm_provider
from app.providers.base import BaseLLMProvider
from app.models.agent import Agent
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class ResponseGenerator:
    """
    Generates AI responses using configured LLM provider.
    Handles retries, errors, and response validation.
    """
    
    def __init__(self, llm_provider: BaseLLMProvider | None = None):
        """
        Initialize response generator.
        
        Args:
            llm_provider: LLM provider instance (uses default if None)
        """
        self.llm = llm_provider or get_llm_provider()
    
    async def generate_response(
        self,
        context: List[Dict[str, str]],
        agent: Agent,
        temperature: float | None = None,
        max_tokens: int | None = None
    ) -> str:
        """
        Generate AI response.
        
        Args:
            context: List of message dicts (system, user, assistant)
            agent: Agent model
            temperature: Sampling temperature (uses config default if None)
            max_tokens: Max tokens (uses config default if None)
            
        Returns:
            Generated response text
            
        Raises:
            Exception: If generation fails after retries
        """
        temperature = temperature or settings.AI_TEMPERATURE
        max_tokens = max_tokens or settings.AI_MAX_TOKENS
        
        # Attempt generation with retries
        last_error = None
        for attempt in range(settings.AGENT_MAX_RETRIES):
            try:
                logger.debug(
                    f"Generating response for agent {agent.name} "
                    f"(attempt {attempt + 1}/{settings.AGENT_MAX_RETRIES})"
                )
                
                response = await self.llm.generate(
                    messages=context,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    top_p=settings.AI_TOP_P
                )
                
                # Validate response
                if not response or not response.strip():
                    logger.warning(f"Empty response from LLM on attempt {attempt + 1}")
                    continue
                
                logger.info(
                    f"Generated response for {agent.name}: "
                    f"{len(response)} chars"
                )
                
                return response.strip()
                
            except Exception as e:
                last_error = e
                logger.warning(
                    f"Generation attempt {attempt + 1} failed: {e}",
                    exc_info=True if attempt == settings.AGENT_MAX_RETRIES - 1 else False
                )
                
                # If not last attempt, continue to retry
                if attempt < settings.AGENT_MAX_RETRIES - 1:
                    continue
        
        # All retries failed
        error_msg = f"Failed to generate response after {settings.AGENT_MAX_RETRIES} attempts"
        logger.error(f"{error_msg}: {last_error}")
        raise Exception(f"{error_msg}: {str(last_error)}")
    
    async def generate_with_fallback(
        self,
        context: List[Dict[str, str]],
        agent: Agent,
        fallback_response: str = "Hey! Sorry, I'm having trouble responding right now. Give me a sec?"
    ) -> str:
        """
        Generate response with fallback on failure.
        
        Args:
            context: Message context
            agent: Agent model
            fallback_response: Response to use if generation fails
            
        Returns:
            Generated response or fallback
        """
        try:
            return await self.generate_response(context, agent)
        except Exception as e:
            logger.error(f"Generation failed, using fallback: {e}")
            return fallback_response
    
    def validate_response(self, response: str, agent: Agent) -> bool:
        """
        Validate generated response.
        
        Args:
            response: Generated text
            agent: Agent model
            
        Returns:
            True if valid, False otherwise
        """
        if not response or not response.strip():
            return False
        
        # Check for common AI assistant phrases (should be filtered by prompt)
        bad_phrases = [
            "as an ai",
            "i'm here to help",
            "how can i assist",
            "i apologize",
            "i understand you",
        ]
        
        response_lower = response.lower()
        for phrase in bad_phrases:
            if phrase in response_lower:
                logger.warning(
                    f"Response contains bad phrase '{phrase}': {response[:100]}"
                )
                return False
        
        return True


# Global instance
response_generator = ResponseGenerator()


# Helper function
async def generate_agent_response(
    context: List[Dict[str, str]],
    agent: Agent,
    use_fallback: bool = True
) -> str:
    """
    Helper function to generate agent response.
    
    Args:
        context: Message context
        agent: Agent model
        use_fallback: Whether to use fallback on failure
        
    Returns:
        Generated response
    """
    generator = ResponseGenerator()
    
    if use_fallback:
        return await generator.generate_with_fallback(context, agent)
    else:
        return await generator.generate_response(context, agent)
