
from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from app.models.memory import LongTermMemory, MemoryType
from app.models.chat import Chat
from app.models.chat_message import ChatMessage
from app.core.logging import get_logger
from app.core.model_manager import model_manager
import json
import openai
from app.core.config import settings

logger = get_logger(__name__)

class ContextService:
    """
    Service for managing tiered context (Short, Medium, Long-Term).
    Handles persistence, updates, and formatting.
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.client = openai.AsyncOpenAI(
            api_key=settings.GROK_API_KEY,
            base_url=settings.GROK_BASE_URL
        )

    async def get_long_term_context(self, user_id: int, agent_id: int) -> str:
        """Fetch and format long-term memories for a user/agent pair."""
        try:
            result = await self.db.execute(
                select(LongTermMemory)
                .where(
                    and_(
                        LongTermMemory.user_id == user_id,
                        LongTermMemory.agent_id == agent_id
                    )
                )
                .order_by(LongTermMemory.confidence.desc())
            )
            memories = result.scalars().all()
            
            if not memories:
                return ""
                
            formatted = []
            for m in memories:
                formatted.append(f"- [{m.memory_type.value}] {m.content}")
                
            return "\n".join(formatted)
        except Exception as e:
            logger.error(f"Error fetching long-term context: {e}")
            return ""

    async def update_medium_term_context(self, chat: Chat, recent_messages: List[ChatMessage]):
        """
        Analyze conversation to update topic, tone, and open threads.
        This is an O(n) operation with small n (last 10-20 messages).
        """
        # Only update every 5 messages or if no context exists
        if not chat.context_state or len(recent_messages) % 5 == 0:
            logger.info(f"Updating medium-term context for chat {chat.id}")
            
            try:
                # Prepare messages for analysis
                history = "\n".join([f"{'User' if m.sender_user_id else 'Agent'}: {m.content}" for m in recent_messages[-10:]])
                
                analysis_prompt = f"""Analyze the following conversation snippet and update the conversation state.
                
Current state: {json.dumps(chat.context_state or {})}

Conversation snippet:
{history}

Return a JSON object with:
- current_topic: (string) short description of the main topic
- emotional_tone: (string) current mood/tone
- open_threads: (list of strings) unresolved questions or active sub-topics

Rules:
- If a topic has changed, overwrite current_topic.
- If a thread is resolved, remove it.
- Keep it concise.
"""

                current_model = model_manager.get_current_model()
                response = await self.client.chat.completions.create(
                    model=current_model,
                    messages=[
                        {"role": "system", "content": "You are a conversation analyst. Return only valid JSON."},
                        {"role": "user", "content": analysis_prompt}
                    ],
                    temperature=0.3,
                    max_tokens=250,
                )
                
                content = response.choices[0].message.content.strip()
                # Clean JSON
                if content.startswith("```"):
                    content = content.split("```")[1]
                    if content.startswith("json"):
                        content = content[4:].strip()
                
                new_state = json.loads(content)
                new_state["updated_at"] = str(ChatMessage.created_at) # Placeholder for now

                # Idempotent update
                chat.context_state = new_state
                # Note: Session commit is handled by the caller (orchestrator)
                
                logger.debug(f"Updated context_state for chat {chat.id}: {new_state}")
            except Exception as e:
                logger.error(f"Failed to update medium-term context: {e}")

    async def trigger_long_term_memory_update(self, user_id: int, agent_id: int, message_content: str):
        """
        Asynchronously extract new facts/preferences for long-term memory.
        Updates represent stable, non-stale user information.
        """
        try:
            # Prepare extraction prompt
            extraction_prompt = f"""Extract stable user facts, preferences, or traits from this message.
            
Message: "{message_content}"

Return a JSON list of objects:
[
  {{"memory_type": "fact" | "preference" | "emotional_pattern", "content": "short specific string"}}
]

Guidelines:
- Only extract stable information (e.g., "I love hiking", "I am a doctor").
- Ignore temporary states (e.g., "I am tired", "I'm going to the store").
- Be conservative. If nothing stable is found, return empty list [].
"""

            current_model = model_manager.get_current_model()
            response = await self.client.chat.completions.create(
                model=current_model,
                messages=[
                    {"role": "system", "content": "You are an information extraction expert. Return only valid JSON."},
                    {"role": "user", "content": extraction_prompt}
                ],
                temperature=0.1,
                max_tokens=200,
            )
            
            content = response.choices[0].message.content.strip()
            # Basic cleanup
            if "```" in content:
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
            
            new_memories = json.loads(content.strip())
            
            if not isinstance(new_memories, list):
                return

            for mem_data in new_memories:
                m_type_str = mem_data.get("memory_type", "fact").upper()
                try:
                    m_type = MemoryType[m_type_str]
                except KeyError:
                    m_type = MemoryType.FACT
                    
                m_content = mem_data.get("content")
                if not m_content:
                    continue

                # Check for existing similar memory (basic deduplication)
                # In production, we might use vector search or semantic similarity
                existing = await self.db.execute(
                    select(LongTermMemory)
                    .where(
                        and_(
                            LongTermMemory.user_id == user_id,
                            LongTermMemory.agent_id == agent_id,
                            LongTermMemory.content == m_content
                        )
                    )
                )
                if existing.scalar_one_or_none():
                    # Already known, maybe increment reinforcement?
                    continue

                # Save new memory
                new_mem = LongTermMemory(
                    user_id=user_id,
                    agent_id=agent_id,
                    memory_type=m_type,
                    content=m_content,
                    confidence=0.7 # Initial confidence
                )
                self.db.add(new_mem)
                
            # Note: We don't commit here if we want to be side-effect free in some contexts, 
            # but usually background tasks commit their own changes.
            logger.info(f"Long-term memory update completed for user {user_id}. Extracted {len(new_memories)} items.")
            
        except Exception as e:
            logger.error(f"Error in long-term memory update: {e}")

