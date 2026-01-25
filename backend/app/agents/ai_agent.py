"""
Core AI Agent service.
Orchestrates AI responses using Google Gemini, manages prompts, and enforces safety rules.
"""
from typing import Dict, List, Optional
import google.generativeai as genai
from app.core.config import settings
from app.core.logging import get_logger
from app.agents.prompt_builder import PromptBuilder
from app.agents.relationship_engine import RelationshipEngine
from app.core.model_manager import model_manager

logger = get_logger(__name__)


class AIAgent:
    """Main AI agent for generating responses."""
    
    def __init__(self):
        """Initialize AI agent with Gemini client."""
        genai.configure(api_key=settings.GEMINI_API_KEY)
    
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
            
            # Build chat history for Gemini
            # Gemini format: [{'role': 'user'|'model', 'parts': ['message...']}]
            chat_history = []
            
            # Add conversation history (last 10 messages for context)
            if conversation_history:
                for msg in conversation_history[-10:]:
                    role = "user" if msg["sender"] == "user" else "model"
                    # Ensure content is a list of parts
                    chat_history.append({"role": role, "parts": [msg["content"]]})
            
            # Add parent message context if this is a reply
            if parent_message:
                chat_history.append({
                    "role": "user", 
                    "parts": [f"[CONTEXT] The user is replying specifically to this message of yours: '{parent_message}'. Address this directly in your response."]
                })
            
            # Add current user message
            chat_history.append({"role": "user", "parts": [user_message]})
            
            # Try calling Gemini API with rotation on rate limit
            max_retries = len(model_manager.models)
            last_error = None
            
            for attempt in range(max_retries):
                current_model = model_manager.get_current_model()
                try:
                    logger.info(f"Generating AI response using {current_model} (Relationship: {relationship_stage})")
                    
                    model = genai.GenerativeModel(
                        model_name=current_model,
                        system_instruction=system_prompt
                    )
                    
                    # Use a permissive safety config to avoid blocking conversational nuances
                    # Adjust thresholds as necessary for your use case
                    safety_settings = [
                        {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_ONLY_HIGH"},
                        {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_ONLY_HIGH"},
                        {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_ONLY_HIGH"},
                        {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_ONLY_HIGH"},
                    ]

                    response = await model.generate_content_async(
                        chat_history,
                        generation_config=genai.types.GenerationConfig(
                            temperature=0.8,
                            max_output_tokens=150,
                        ),
                        safety_settings=safety_settings
                    )
                    
                    ai_response = response.text.strip()
                    logger.info(f"AI response generated successfully using {current_model}")
                    return ai_response

                except Exception as e:
                    last_error = e
                    error_str = str(e).lower()
                    
                    # Check for rate limit (ResourceExhausted) or other retriable errors
                    retry_codes = ["429", "404", "503", "resource exhausted", "quota", "overloaded", "timeout"]
                    
                    if any(code in error_str for code in retry_codes):
                        logger.warning(f"Model {current_model} failed (Attempt {attempt+1}/{max_retries}) with: {str(e)}. Marking unhealthy...")
                        model_manager.report_failure(current_model)
                        continue
                    else:
                        # Non-model related errors should fail immediately
                        logger.error(f"Non-retriable error with {current_model}: {str(e)}")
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
