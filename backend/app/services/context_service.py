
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
        Update canonical shared group state (topic, general tone, active threads).
        Stored in Chat.context_state.
        """
        if not chat.context_state or len(recent_messages) % 5 == 0:
            logger.info(f"Updating shared group context for chat {chat.id}")
            try:
                history = "\n".join([f"{'User' if m.sender_user_id else 'Agent'}: {m.content}" for m in recent_messages[-15:]])
                
                analysis_prompt = f"""Analyze this group conversation and update the SHARED GROUP STATE.
                
Current Shared State: {json.dumps(chat.context_state or {})}

Conversation History:
{history}

Return JSON with:
- current_topic: (string) core topic of discussion
- group_tone: (string) general emotional atmosphere
- active_threads: (list of strings) unresolved threads or pending questions for the group
- last_interaction_at: (ISO timestamp)
"""

                current_model = model_manager.get_current_model()
                response = await self.client.chat.completions.create(
                    model=current_model,
                    messages=[
                        {"role": "system", "content": "You are a group conversation architect. Return only valid JSON."},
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
        Update per-agent view of the conversation (agent's perspective on user and other agents).
        Stored in ChatParticipant.context_state.
        """
        if not participant.context_state or len(recent_messages) % 5 == 0:
            logger.info(f"Updating agent {participant.agent_id} Medium-Term context in chat {participant.chat_id}")
            try:
                history = "\n".join([f"{'User' if m.sender_user_id else 'Agent'}: {m.content}" for m in recent_messages[-10:]])
                
                analysis_prompt = f"""Analyze the conversation from YOUR (the agent's) perspective.
                
Your Current Perspective: {json.dumps(participant.context_state or {})}

Recent History:
{history}

Return JSON with:
- my_perception_of_user: (string) how you currently feel about the user
- my_perception_of_other_agents: (dict) mapping agent names/IDs to your current view of them
- unresolved_for_me: (list) things YOU specifically need to address or follow up on
- emotional_tone_for_me: (string) how you are feeling in this moment
"""

                current_model = model_manager.get_current_model()
                response = await self.client.chat.completions.create(
                    model=current_model,
                    messages=[
                        {"role": "system", "content": "You are an AI agent analyzing your own conversational state. Return only valid JSON."},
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

