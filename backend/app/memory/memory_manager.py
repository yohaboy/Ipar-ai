"""
Memory management system.
Extracts and updates user preferences from conversations.
"""
from typing import Dict, List
import openai
import json
from app.core.config import settings
from app.core.logging import get_logger
from app.core.model_manager import model_manager

logger = get_logger(__name__)


class MemoryManager:
    """Manages incremental learning and memory updates."""
    
    def __init__(self):
        """Initialize memory manager with OpenAI client."""
        self.client = openai.AsyncOpenAI(
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL
        )
    
    async def extract_user_info(
        self,
        user_message: str,
        current_memory: Dict,
    ) -> Dict:
        """
        Extract user information from message using AI.
        Returns updated memory fields.
        """
        try:
            extraction_prompt = f"""Analyze this user message and extract any personal information, preferences, or traits.

User message: "{user_message}"

Current known information:
- Likes: {current_memory.get('likes', {})}
- Dislikes: {current_memory.get('dislikes', {})}
- Traits: {current_memory.get('traits', {})}

Extract ONLY new information. Return in JSON format:
{{
    "likes": {{"topic": "brief description"}},
    "dislikes": {{"topic": "brief description"}},
    "traits": {{"trait": "brief description"}},
    "conversation_style": {{"aspect": "description"}}
}}

If no new information, return empty objects. Be conservative - only extract clear, explicit information."""

            # Try calling AI with rotation logic
            # Retry through the entire list of models if needed
            max_retries = len(model_manager.models)
            last_error = None
            extracted = None

            for attempt in range(max_retries):
                current_model = model_manager.get_current_model()
                try:
                    logger.info(f"Extracting user info using {current_model}")
                    response = await self.client.chat.completions.create(
                        model=current_model,
                        messages=[
                            {"role": "system", "content": "You are a precise information extraction assistant. Return only valid JSON."},
                            {"role": "user", "content": extraction_prompt}
                        ],
                        temperature=0.3,
                        max_tokens=200,
                    )
                    
                    content = response.choices[0].message.content.strip()
                    # Basic markdown cleaner if model returns ```json ... ```
                    if content.startswith("```"):
                        content = content.split("```")[1]
                        if content.startswith("json"):
                            content = content[4:].strip()
                            
                    extracted = json.loads(content)
                    break # Success!

                except Exception as e:
                    last_error = e
                    error_str = str(e).lower()
                    retry_codes = ["429", "404", "400", "402", "rate limit", "not found", "bad request", "payment"]
                    
                    if any(code in error_str for code in retry_codes):
                        logger.warning(f"Model {current_model} failed during extraction (Attempt {attempt+1}/{max_retries}) with: {str(e)}. Rotating...")
                        model_manager.rotate_model()
                        continue
                    else:
                        raise e

            if not extracted:
                logger.error(f"Exhausted ALL {max_retries} models during extraction. Last error: {str(last_error)}")
                raise last_error or Exception("Failed to extract info")
            
            # Merge with current memory
            updated_memory = {
                "likes": {**current_memory.get("likes", {}), **extracted.get("likes", {})},
                "dislikes": {**current_memory.get("dislikes", {}), **extracted.get("dislikes", {})},
                "traits": {**current_memory.get("traits", {}), **extracted.get("traits", {})},
                "conversation_style": {**current_memory.get("conversation_style", {}), **extracted.get("conversation_style", {})},
            }
            
            logger.info(f"Extracted new user information: {extracted}")
            return updated_memory
            
        except Exception as e:
            logger.error(f"Error extracting user info: {str(e)}")
            # Return current memory unchanged on error
            return {
                "likes": current_memory.get("likes", {}),
                "dislikes": current_memory.get("dislikes", {}),
                "traits": current_memory.get("traits", {}),
                "conversation_style": current_memory.get("conversation_style", {}),
            }
    
    @staticmethod
    def should_update_memory(message_count: int) -> bool:
        """
        Determine if memory should be updated.
        Update every 3-5 messages to avoid excessive API calls.
        """
        return message_count % 4 == 0
