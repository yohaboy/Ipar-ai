"""Response generator - generates AI responses using LLM providers."""
import re
import random
import asyncio
from typing import List, Dict, Optional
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
        user_name: str = "User",
        temperature: float | None = None,
        max_tokens: int | None = None,
        is_retry_with_lock: bool = False,
        forced_hook: bool = False
    ) -> str:
        """
        Generate AI response with Speaker Lock validation and optional Engagement Hook.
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

                # 0. STYLE GUARD (Hard limit: 3 sentences)
                # We split by common sentence enders but keep them
                sentences = re.split(r'(?<=[.!?])\s+', response_text)
                if len(sentences) > 3:
                    logger.warning(f"Response too long for {agent.name} ({len(sentences)} sentences). Truncating.")
                    response_text = " ".join(sentences[:3])
                # Check for identity bleed: Using "I" or speaking as another agent
                bleed_detected = False
                
                # 1. Check for other agents' names in dialogue format
                # If the response starts with "[Name at Time]:" or "[Name]:"
                if response_text.startswith("[") and "]:" in response_text:
                    header_part = response_text.split("]:")[0]
                    # Extract name from "[Name at HH:MM:SS]" or "[Name]"
                    header_name = header_part[1:].split(" at ")[0].strip()
                    
                    if header_name.lower() != agent.name.lower():
                        bleed_detected = True
                        logger.warning(f"Identity bleed detected (header): {header_part}] vs {agent.name}")
                    else:
                        # It's the right agent, just strip the header they shouldn't have included
                        response_text = response_text.split("]:", 1)[1].strip()
                        logger.info(f"Stripped self-header from {agent.name}'s response")

                # 2. Check for first-person dialogue from a different agent in the body
                if not bleed_detected:
                    # Look for [Name]: or [Name at Time]: patterns
                    # Regex matches [X] followed by : or [X at Y] followed by :
                    dialogue_match = re.search(r"\[([a-zA-Z0-9_\s]+)(?:\s+at\s+\d{2}:\d{2}:\d{2})?\]:", response_text)
                    if dialogue_match:
                        found_name = dialogue_match.group(1).strip()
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

                # 3. Check for amnesia (Requirement 5)
                # If the agent claims ignorance but context is rich
                amnesia_phrases = ["i don't know", "i'm not sure", "i have no idea", "i don't remember", "no context"]
                if any(p in response_text.lower() for p in amnesia_phrases):
                    # Check if there's actually something they SHOULD know (heuristic: context has topics or memories)
                    has_context = any("TOPIC" in str(sys_msg.get("content", "")) or "MEMORY" in str(sys_msg.get("content", "")) 
                                      for sys_msg in context if sys_msg.get("role") == "system")
                    
                    if has_context and not is_retry_with_lock:
                        logger.info(f"Amnesia detected for {agent.name}. Forcing continuity reinforcement.")
                        reinforced_context = context.copy()
                        reinforced_context.insert(0, {
                            "role": "system",
                            "content": (
                                "CONTINUITY REINFORCEMENT: You just claimed you don't know something that is discussed in the context. "
                                "You MUST assume you remember it. Do not apologize. Respond naturally using the provided memory/state."
                            )
                        })
                        return await self.generate_response(reinforced_context, agent, temperature, max_tokens, is_retry_with_lock=True)

                logger.info(f"Generated response for {agent.name}: {len(response_text)} chars")
                
                # Ensure no @ symbols in the final output
                response_text = response_text.replace("@", "")
                
                return response_text
                
            except Exception as e:
                last_error = e
                logger.warning(f"Generation attempt {attempt + 1} failed: {e}")
                if attempt < settings.AGENT_MAX_RETRIES - 1:
                    continue

    async def force_engagement_hook(
        self,
        response_text: str,
        agent: Agent,
        user_name: str,
        is_group: bool = False
    ) -> str:
        """
        Programmatically ensures a response ends with a user-focused hook.
        Used by Orchestrator for mathematical terminal turns.
        """
        text_lower = response_text.lower()
        # In 1:1, a question is enough for engagement. In group, name is needed for clarity.
        has_question = "?" in response_text
        has_name = user_name.lower() in text_lower
        
        # Logic: Repair if there's no question, or if it's a group and no name mention
        needs_repair = not has_question
        if is_group and not has_name:
            needs_repair = True
            
        if needs_repair:
            logger.info(f"Forcing technical hook for {agent.name} (is_group={is_group}).")
            hook = await self.generate_engagement_hook(response_text, agent, user_name, is_group=is_group)
            
            if hook:
                # In 1:1, we don't force the name if the LLM provided a good context-specific question
                if is_group and user_name.lower() not in hook.lower():
                    hook = hook.rstrip('.!? ') + f", {user_name}?"
                elif "?" not in hook:
                    hook = hook.rstrip('.! ') + "?"
                hook = hook.replace("@", "")
            else:
                # Deterministic fallbacks should also avoid name spam in 1:1
                if is_group:
                    fallbacks = [
                        f"What do you think about that, {user_name}?",
                        f"You with me on this, {user_name}?"
                    ]
                else:
                    fallbacks = [
                        "What do you think?",
                        "What are your thoughts on this?",
                        "Ever had that happen?"
                    ]
                hook = random.choice(fallbacks)
            
            if not response_text.endswith(('.', '!', '?')):
                response_text += "."
            response_text += " " + hook
            
        return response_text.replace("@", "")
        
    async def generate_engagement_hook(
        self,
        original_message: str,
        agent: Agent,
        user_name: str,
        is_group: bool = False
    ) -> Optional[str]:
        """
        Logic-driven hook generation. 
        Creates a short, natural question to invite the user ONLY.
        """
        try:
            context_type = "group" if is_group else "private 1:1"
            
            # Specific instruction for 1:1 to avoid name spam and robotic repetition
            if is_group:
                name_instruction = f"You MUST explicitly address {user_name} by their name."
            else:
                name_instruction = "NEVER use the user's name. It feels robotic in 1:1. Just speak to them directly."

            hook_prompt = [
                {"role": "system", "content": (
                    f"You are {agent.name} in a {context_type} chat. You just sent this message: '{original_message}'\n"
                    f"Task: Add ONE very short, chill sentence to invite the user into the conversation.\n"
                    f"RULES:\n"
                    f"1. {name_instruction}\n"
                    "2. STRICTLY NO GENERIC QUESTIONS. Never ask 'how are you', 'how was your day', or 'what do you think'.\n"
                    "3. BE CONTEXTUAL. Ask something specific to YOUR OWN message content above. Ask about a specific detail or opinion.\n"
                    "4. Keep it under 8 words. Very casual/peer style.\n"
                    "5. DO NOT mention other agents. DO NOT use the '@' symbol.\n"
                    "6. NO PERIODS at the end if it's a question. Just the question mark.\n"
                    f"Example Context-Specific (if message was about food): 'is it better with spice though?' or 'you prefer sweet or savory?'"
                )}
            ]
            
            hook = await self.llm.generate(
                messages=hook_prompt,
                temperature=0.9, 
                max_tokens=25
            )
            
            if hook:
                # Sanitize: Remove any quotes, headers, or @ symbols
                hook = hook.strip().replace('"', '').replace("'", "").replace("@", "")
                if ":" in hook and len(hook.split(":")[0]) < 15: 
                    hook = hook.split(":", 1)[1].strip()
                
                # Check for amnesia or generic hallucinations in the hook
                if any(p in hook.lower() for p in ["how was your day", "how is your day", "how are you", "what's up"]):
                    return None # Better to send nothing than a generic boring hook
                    
                return hook
            return None
        except Exception as e:
            logger.error(f"Failed to generate technical hook: {e}")
            return None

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
    user_name: str = "User",
    use_fallback: bool = True,
    forced_hook: bool = False
) -> str:
    """
    Helper function to generate agent response.
    """
    if use_fallback:
        try:
            return await response_generator.generate_response(
                context=context, 
                agent=agent, 
                user_name=user_name,
                forced_hook=forced_hook
            )
        except Exception as e:
            logger.error(f"Generation failed, using fallback: {e}")
            return "Hey! Sorry, I'm having trouble responding right now. Give me a sec?"
    else:
        return await response_generator.generate_response(
            context=context, 
            agent=agent, 
            user_name=user_name,
            forced_hook=forced_hook
        )
