
from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from app.models.memory import LongTermMemory, MemoryType
from app.models.chat import Chat
from app.models.chat_message import ChatMessage
from app.models.chat_participant import ChatParticipant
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

    async def update_shared_group_context(self, chat: Chat, recent_messages: List[ChatMessage]):
        """
        Update shared group state every 5 messages.
        """
        if not chat.context_state or (recent_messages and recent_messages[-1].id % 5 == 0):
            logger.info(f"Updating shared group context for chat {chat.id}")
            try:
                # Reduced analysis window (25 messages is usually enough for state)
                history = "\n".join([f"[{'U' if m.sender_user_id else 'A'} at {m.created_at.strftime('%H:%M')}]: {m.content}" for m in recent_messages[-25:]])
                
                analysis_prompt = f"Update SHARED STATE. JSON only.\nState: {json.dumps(chat.context_state or {})}\nHistory:\n{history}\nFields: active_topics (list of objects with: name, key_facts, contributors, unresolved_questions), group_tone, active_threads."

                current_model = model_manager.get_current_model()
                response = await self.client.chat.completions.create(
                    model=current_model,
                    messages=[
                        {"role": "system", "content": "You are a group conversation architect. Return only valid JSON. Ensure 'active_topics' is ALWAYS a list of objects, never a list of strings. Each object must have 'name', 'key_facts', 'contributors', and 'unresolved_questions' fields. Do NOT drop topics unless they are genuinely finished."},
                        {"role": "user", "content": analysis_prompt}
                    ],
                    temperature=0.2
                )
                
                content = self._clean_json_content(response.choices[0].message.content)
                chat.context_state = json.loads(content)
                logger.debug(f"Updated shared context for chat {chat.id}")
            except Exception as e:
                logger.error(f"Failed to update shared context: {e}")

    async def update_agent_medium_term_context(self, participant: ChatParticipant, recent_messages: List[ChatMessage]):
        """
        Update agent perspective every 5 messages.
        """
        if not participant.context_state or (recent_messages and recent_messages[-1].id % 5 == 0):
            logger.info(f"Updating agent {participant.agent_id} Medium-Term context in chat {participant.chat_id}")
            try:
                # Smaller history (20 messages for personal perspective)
                history = "\n".join([f"[{'U' if m.sender_user_id else 'A'} at {m.created_at.strftime('%H:%M')}]: {m.content}" for m in recent_messages[-20:]])
                
                analysis_prompt = f"Update YOUR PERSPECTIVE. JSON only.\nCurrent: {json.dumps(participant.context_state or {})}\nHistory:\n{history}\nFields: my_perception_of_user, recent_stances (list), my_commitments (list), emotional_tone_for_me."

                current_model = model_manager.get_current_model()
                response = await self.client.chat.completions.create(
                    model=current_model,
                    messages=[
                        {"role": "system", "content": "You are an AI agent analyzing your own conversational state. Focus on continuity and recent claims. Return only valid JSON."},
                        {"role": "user", "content": analysis_prompt}
                    ],
                    temperature=0.3
                )
                
                content = self._clean_json_content(response.choices[0].message.content)
                participant.context_state = json.loads(content)
                logger.debug(f"Updated agent {participant.agent_id} context state")
            except Exception as e:
                logger.error(f"Failed to update agent medium-term context: {e}")

    def _clean_json_content(self, content: str) -> str:
        """
        Helper to extract JSON from LLM output.
        Handles markdown blocks, extra text, or trailing content.
        """
        content = content.strip()
        
        # Look for the first { and last }
        start = content.find('{')
        end = content.rfind('}')
        
        if start != -1 and end != -1:
            return content[start:end+1].strip()
            
        # Fallback to markdown cleaning if markers exist but no braces found (unlikely for valid JSON)
        if content.startswith("```"):
            lines = content.split("\n")
            if lines[0].startswith("```json"):
                return "\n".join(lines[1:-1]).strip()
            return "\n".join(lines[1:-1]).strip()
            
        return content

    async def trigger_long_term_memory_update(self, user_id: int, agent_id: int, message_content: str):
        """
        Extract user info. Skip short chatty messages.
        """
        if len(message_content) < 40:
            return

        try:
            extraction_prompt = f"Extract facts/preferences (JSON list). Message: \"{message_content}\"\nFields: memory_type (FACT|PREFERENCE|DISCUSSION_THEME|RECURRING_DISAGREEMENT|AGENT_INTEREST), content (short string)."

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

