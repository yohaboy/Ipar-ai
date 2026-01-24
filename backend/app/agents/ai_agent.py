"""
Core AI Agent service.
Orchestrates AI responses using OpenAI, manages prompts, and enforces safety rules.
"""
from typing import Dict, List, Optional
import openai
from app.core.config import settings
from app.core.logging import get_logger
from app.agents.prompt_builder import PromptBuilder
from app.agents.relationship_engine import RelationshipEngine
from app.core.model_manager import model_manager

logger = get_logger(__name__)


class AIAgent:
    """Main AI agent for generating responses."""
    
    def __init__(self):
        """Initialize AI agent with OpenAI client."""
        self.client = openai.AsyncOpenAI(
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL
        )
        self.model = settings.OPENAI_MODEL
    
    async def generate_response(
        self,
        user_message: str,
        ai_profile: Dict,
        user_memory: Dict,
        conversation_history: Optional[List[Dict]] = None,
        parent_message: Optional[str] = None,
    ) -> str:
        """
        Generate AI response based on user message and context.
        
        Args:
            user_message: The user's message
            ai_profile: AI personality and traits
            user_memory: Learned information about user
            conversation_history: Recent conversation history
        
        Returns:
            AI response string
        """
        try:
            # Build system prompt
            relationship_stage = user_memory.get("relationship_stage", "stranger")
            system_prompt = PromptBuilder.build_system_prompt(
                ai_profile=ai_profile,
                user_memory=user_memory,
                relationship_stage=relationship_stage,
            )
            
            # Add explicit content warning
            intimacy_level = user_memory.get("intimacy_level", 0.0)
            content_warning = PromptBuilder.build_explicit_content_warning(
                relationship_stage, intimacy_level
            )
            system_prompt += f"\n\nCONTENT MODERATION: {content_warning}"
            
            # Build messages for API call
            messages = [{"role": "system", "content": system_prompt}]
            
            # Add conversation history (last 10 messages for context)
            if conversation_history:
                for msg in conversation_history[-10:]:
                    role = "user" if msg["sender"] == "user" else "assistant"
                    messages.append({"role": role, "content": msg["content"]})
            
            # Add parent message context if this is a reply
            # We add it as a system note or just immediate context before the user message
            if parent_message:
                messages.append({
                    "role": "system", 
                    "content": f"[CONTEXT] The user is replying specifically to this message of yours: '{parent_message}'. Address this directly in your response."
                })
            
            # Add current user message
            messages.append({"role": "user", "content": user_message})
            
            # Try calling OpenAI API with rotation on rate limit
            # Retry through the entire list of models if needed
            max_retries = len(model_manager.models)
            last_error = None
            
            for attempt in range(max_retries):
                current_model = model_manager.get_current_model()
                try:
                    logger.info(f"Generating AI response using {current_model} (Relationship: {relationship_stage})")
                    
                    response = await self.client.chat.completions.create(
                        model=current_model,
                        messages=messages,
                        temperature=0.8,
                        max_tokens=150,
                        presence_penalty=0.6,
                        frequency_penalty=0.3,
                    )
                    
                    ai_response = response.choices[0].message.content.strip()
                    logger.info(f"AI response generated successfully using {current_model}")
                    return ai_response

                except Exception as e:
                    last_error = e
                    # Check for rate limit (429), endpoint missing (404), invalid model (400), or provider limit (402)
                    error_str = str(e).lower()
                    retry_codes = ["429", "404", "400", "402", "rate limit", "not found", "bad request", "payment"]
                    
                    if any(code in error_str for code in retry_codes):
                        logger.warning(f"Model {current_model} failed (Attempt {attempt+1}/{max_retries}) with: {str(e)}. Marking unhealthy...")
                        model_manager.report_failure(current_model)
                        continue
                    else:
                        # Non-model related errors (e.g. invalid API key) should fail immediately
                        raise e

            # If we reach here, we exhausted all models
            logger.error(f"Exhausted ALL {max_retries} models. Last error: {str(last_error)}")
            return "Sorry, I'm having trouble thinking right now. Can you say that again?"
            
        except Exception as e:
            logger.error(f"Unhandled error in AI agent: {str(e)}")
            return "Sorry, I'm having trouble thinking right now. Can you say that again?"
    
    async def check_for_age_joke(self, user_message: str) -> Optional[str]:
        """
        Check if user is joking about being underage.
        Returns a humorous response if detected, None otherwise.
        """
        age_joke_indicators = [
            "i'm 17", "i'm 16", "i'm 15", "i'm under 18",
            "im 17", "im 16", "im 15", "im under 18",
            "not 18 yet", "still 17", "turning 18",
        ]
        
        message_lower = user_message.lower()
        
        for indicator in age_joke_indicators:
            if indicator in message_lower:
                return PromptBuilder.build_age_joke_response()
        
        return None
    
    def should_trigger_rejection(self, user_memory: Dict) -> bool:
        """
        Determine if AI should trigger rejection behavior.
        Based on rejection risk probability.
        """
        rejection_risk = user_memory.get("rejection_risk", 0.0)
        return RelationshipEngine.should_reject(rejection_risk)
    
    async def generate_rejection_message(
        self,
        ai_profile: Dict,
        user_memory: Dict,
    ) -> str:
        """
        Generate a gentle rejection message.
        Should be emotionally intelligent and kind.
        """
        relationship_stage = user_memory.get("relationship_stage", "stranger")
        
        rejection_prompts = {
            "stranger": f"I appreciate you reaching out, but I think we should get to know each other better first. Let's just chat as friends for now?",
            "acquaintance": f"Hey, I really enjoy talking to you, but I'm not sure we're on the same page about where this is going. Can we just be friends?",
            "friend": f"I value our friendship a lot, but I don't think I'm feeling the same way you might be. I hope we can still be close friends though.",
        }
        
        return rejection_prompts.get(
            relationship_stage,
            "I think we should take things slower. Let's see where this naturally goes, okay?"
        )
