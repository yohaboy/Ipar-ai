"""Response generator - generates AI responses using LLM providers."""
import re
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
        max_tokens: int | None = None,
        is_retry_with_lock: bool = False
    ) -> str:
        """
        Generate AI response with Speaker Lock validation.
        """
        temperature = temperature or settings.AI_TEMPERATURE
        max_tokens = max_tokens or settings.AI_MAX_TOKENS
        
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
                
                if not response or not response.strip():
                    logger.warning(f"Empty response from LLM on attempt {attempt + 1}")
                    continue

                response_text = response.strip()
                
                # OUTPUT VALIDATION RULE (SILENT)
                # Check for identity bleed: Using "I" or speaking as another agent
                bleed_detected = False
                
                # 1. Check for other agents' names in dialogue format
                # If the response starts with "[OtherName]:"
                if response_text.startswith("[") and "]:" in response_text:
                    header = response_text.split("]:")[0] + "]"
                    if header.lower() != f"[{agent.name.lower()}]":
                        bleed_detected = True
                        logger.warning(f"Identity bleed detected (header): {header} vs {agent.name}")

                # 2. Check for first-person dialogue from a different agent in the body
                # (e.g. including "[Sarah]: hello" inside the response if I am Alex)
                if not bleed_detected:
                    # Look for [Name]: patterns where Name != current agent name
                    # Allow [User]: or common names
                    dialogue_match = re.search(r"\[([a-zA-Z0-9_\s]+)\]:", response_text)
                    if dialogue_match:
                        found_name = dialogue_match.group(1)
                        if found_name.lower() != agent.name.lower():
                            bleed_detected = True
                            logger.warning(f"Identity bleed detected (inline): {found_name} in {agent.name}'s response")

                if bleed_detected and not is_retry_with_lock:
                    logger.info(f"Reinforcing Speaker Lock for {agent.name} and regenerating.")
                    
                    # Reinforce the context
                    reinforced_context = context.copy()
                    reinforced_context.insert(0, {
                        "role": "system", 
                        "content": (
                            f"SPEAKER LOCK REINFORCEMENT:\n"
                            f"You are {agent.name}. DO NOT speak as anyone else.\n"
                            f"NEVER include dialogue headers like [Name]: for others.\n"
                            f"Respond ONLY as yourself."
                        )
                    })
                    
                    # Single-pass regeneration
                    return await self.generate_response(
                        reinforced_context, 
                        agent, 
                        temperature, 
                        max_tokens, 
                        is_retry_with_lock=True
                    )

                # If bleed detected on the retry, respond minimally and safely
                if bleed_detected and is_retry_with_lock:
                    logger.warning(f"Bleed still detected after retry for {agent.name}. Returning minimal response.")
                    # Strip any headers if present
                    if "]:" in response_text:
                        parts = response_text.split("]:", 1)
                        if len(parts) > 1:
                            return parts[1].strip()
                    return "..." # Minimal fallback

                logger.info(f"Generated response for {agent.name}: {len(response_text)} chars")
                return response_text
                
            except Exception as e:
                last_error = e
                logger.warning(f"Generation attempt {attempt + 1} failed: {e}")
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
    if use_fallback:
        return await response_generator.generate_with_fallback(context, agent)
    else:
        return await response_generator.generate_response(context, agent)
