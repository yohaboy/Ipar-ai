"""
Context Service — Tiered Context Management.

Implements the three-tier memory architecture defined in the
Multi-Agent Conversational Orchestration Architecture spec:

  A. Short-Term Memory (Working Context)
     - Last 2 messages per agent + user
     - Current topic, topic genre, topic center
     - Goal-oriented flag, continuing/changing flag

  B. Long-Term Memory (Persistent Identity Context)
     - Per-agent personality base, interests, interest thresholds
     - Summarized conversation history, major interaction events

  C. Collective Context Generator
     - Pre-response summarized state merging STM + relevant LTM
     - All agents share this world-state view
     - Each agent responds from its own identity perspective
"""

from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from app.models.memory import LongTermMemory, MemoryType
from app.models.chat import Chat
from app.models.chat_message import ChatMessage
from app.models.chat_participant import ChatParticipant
from app.models.agent import Agent
from app.core.logging import get_logger
from app.core.model_manager import model_manager
import json
import openai
from app.core.config import settings

logger = get_logger(__name__)


class ContextService:
    """
    Service for managing tiered context (Short, Medium, Long-Term).
    Handles persistence, updates, and the Collective Context Generator.
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.client = openai.AsyncOpenAI(
            api_key=settings.GROK_API_KEY,
            base_url=settings.GROK_BASE_URL
        )

    # -----------------------------------------------------------------------
    # LONG-TERM MEMORY (Persistent Identity Context — Spec §B)
    # -----------------------------------------------------------------------

    async def get_long_term_context(self, user_id: int, agent_id: int) -> str:
        """Fetch and format long-term memories for a user/agent pair."""
        try:
            result = await self.db.execute(
                select(LongTermMemory)
                .where(
                    and_(
                        LongTermMemory.user_id == user_id,
                        LongTermMemory.agent_id == agent_id,
                        LongTermMemory.memory_type != MemoryType.AGENT_INTEREST  # separate path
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

    async def trigger_long_term_memory_update(
        self, user_id: int, agent_id: int, message_content: str
    ):
        """
        Extract user info from message.
        Skip short chatty messages (< 40 chars).
        """
        if len(message_content) < 40:
            return

        try:
            extraction_prompt = (
                f"Extract facts/preferences (JSON list). Message: \"{message_content}\"\n"
                f"Fields: memory_type (FACT|PREFERENCE|DISCUSSION_THEME|RECURRING_DISAGREEMENT|AGENT_INTEREST), "
                f"content (short string)."
            )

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

                existing = await self.db.execute(
                    select(LongTermMemory).where(
                        and_(
                            LongTermMemory.user_id == user_id,
                            LongTermMemory.agent_id == agent_id,
                            LongTermMemory.content == m_content
                        )
                    )
                )
                if existing.scalar_one_or_none():
                    continue

                new_mem = LongTermMemory(
                    user_id=user_id,
                    agent_id=agent_id,
                    memory_type=m_type,
                    content=m_content,
                    confidence=0.7
                )
                self.db.add(new_mem)

            logger.info(
                f"Long-term memory update completed for user {user_id}. "
                f"Extracted {len(new_memories)} items."
            )

        except Exception as e:
            logger.error(f"Error in long-term memory update: {e}")

    # -----------------------------------------------------------------------
    # SHORT-TERM MEMORY / SHARED GROUP CONTEXT (Spec §A + §C)
    # -----------------------------------------------------------------------

    async def update_shared_group_context(
        self, chat: Chat, recent_messages: List[ChatMessage]
    ):
        """
        Update the shared group context state (Short-Term Memory + Collective Context).

        STM schema per spec §A:
          - last 2 messages per sender (handled at prompt-build time)
          - current_topic: str
          - topic_genre: "casual" | "debate" | "goal-driven" | "emotional" | "random"
          - topic_center: who/what is being discussed
          - is_goal_oriented: bool
          - topic_continuing: bool (vs. topic just changed)
          - active_topics: list of rich topic objects
          - group_tone: str
          - active_threads: list of open questions/threads
          - major_events: list of recent conflict/alliance/significant moments
        """
        # Update every 5 messages OR on first call
        if not chat.context_state or (
            recent_messages and len(recent_messages) > 0 and
            recent_messages[-1].id % 5 == 0
        ):
            logger.info(f"Updating shared group context (STM+Collective) for chat {chat.id}")
            try:
                history = "\n".join([
                    f"[{'U' if m.sender_user_id else 'A'} at {m.created_at.strftime('%H:%M')}]: {m.content}"
                    for m in recent_messages[-25:]
                ])

                prev_state = json.dumps(chat.context_state or {})

                analysis_prompt = (
                    f"Update SHARED CONVERSATIONAL STATE. Return JSON only.\n"
                    f"Previous State: {prev_state}\n"
                    f"Recent History:\n{history}\n\n"
                    f"Required JSON fields:\n"
                    f"  current_topic (string — main topic right now),\n"
                    f"  topic_genre (one of: casual, debate, goal-driven, emotional, random),\n"
                    f"  topic_center (who or what is being discussed — name or 'group'),\n"
                    f"  is_goal_oriented (bool — is the conversation working toward an outcome?),\n"
                    f"  topic_continuing (bool — same topic as before? false = topic just changed),\n"
                    f"  active_topics (list of objects with: name, key_facts[], contributors[], unresolved_questions[]),\n"
                    f"  group_tone (string — overall emotional atmosphere),\n"
                    f"  active_threads (list of strings — open questions or unresolved threads),\n"
                    f"  major_events (list of strings — notable conflicts, alliances, or significant moments)."
                )

                current_model = model_manager.get_current_model()
                response = await self.client.chat.completions.create(
                    model=current_model,
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "You are a conversation state analyst. "
                                "Return ONLY valid JSON. "
                                "Ensure 'active_topics' is a list of objects with "
                                "name, key_facts, contributors, unresolved_questions. "
                                "Do NOT drop topics unless genuinely concluded. "
                                "'topic_genre' must be exactly one of: "
                                "casual, debate, goal-driven, emotional, random."
                            )
                        },
                        {"role": "user", "content": analysis_prompt}
                    ],
                    temperature=0.2
                )

                content = self._clean_json_content(response.choices[0].message.content)
                chat.context_state = json.loads(content)
                logger.debug(f"Updated shared context for chat {chat.id}: {chat.context_state.get('current_topic')}")

            except Exception as e:
                logger.error(f"Failed to update shared context: {e}")

    # -----------------------------------------------------------------------
    # AGENT MEDIUM-TERM / PERSONAL PERSPECTIVE (per-agent STM)
    # -----------------------------------------------------------------------

    async def update_agent_medium_term_context(
        self, participant: ChatParticipant, recent_messages: List[ChatMessage]
    ):
        """
        Update each agent's personal perspective (medium-term context).

        Fields per spec §A (per-agent view):
          - my_perception_of_user
          - my_perception_of_other_agents
          - recent_stances (list)
          - my_commitments (list)
          - emotional_reactions (list)
          - emotional_tone_for_me
          - unresolved_for_me (list)
          - interest_signals (dict — topics I'm drawn to right now)
        """
        if not participant.context_state or (
            recent_messages and len(recent_messages) > 0 and
            recent_messages[-1].id % 5 == 0
        ):
            logger.info(
                f"Updating agent {participant.agent_id} medium-term context in chat {participant.chat_id}"
            )
            try:
                history = "\n".join([
                    f"[{'U' if m.sender_user_id else 'A'} at {m.created_at.strftime('%H:%M')}]: {m.content}"
                    for m in recent_messages[-20:]
                ])

                analysis_prompt = (
                    f"Update YOUR PERSONAL PERSPECTIVE on this conversation. JSON only.\n"
                    f"Current State: {json.dumps(participant.context_state or {})}\n"
                    f"Recent History:\n{history}\n\n"
                    f"Fields: my_perception_of_user, my_perception_of_other_agents, "
                    f"recent_stances (list), my_commitments (list), emotional_reactions (list), "
                    f"emotional_tone_for_me, unresolved_for_me (list), "
                    f"interest_signals (dict of topic→score, e.g. {{\"travel\": 0.8}})."
                )

                current_model = model_manager.get_current_model()
                response = await self.client.chat.completions.create(
                    model=current_model,
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "You are an AI agent analyzing your own conversational state. "
                                "Focus on continuity and recent claims. Return only valid JSON."
                            )
                        },
                        {"role": "user", "content": analysis_prompt}
                    ],
                    temperature=0.3
                )

                content = self._clean_json_content(response.choices[0].message.content)
                participant.context_state = json.loads(content)
                logger.debug(f"Updated agent {participant.agent_id} context state")
            except Exception as e:
                logger.error(f"Failed to update agent medium-term context: {e}")

    # -----------------------------------------------------------------------
    # COLLECTIVE CONTEXT GENERATOR (Spec §C)
    # -----------------------------------------------------------------------

    async def generate_collective_context(
        self,
        chat: Chat,
        recent_messages: List[ChatMessage],
        agent: Agent,
        user_id: int,
        agent_interests: Optional[List[Dict]] = None
    ) -> str:
        """
        Generate the Collective Context block for a specific agent.

        Per spec §C:
        - Merges STM (shared group context) + relevant LTM (agent's interests/memories)
        - All agents receive the same shared world-state baseline.
        - Each agent's response is then shaped by its own identity perspective.

        Returns a formatted context string to inject into system prompts.
        """
        parts = []

        # 1. Shared world-state (from STM)
        if chat.context_state:
            shared = chat.context_state
            parts.append("=== SHARED WORLD STATE (ALL AGENTS SEE THIS) ===")

            topic = shared.get("current_topic", "general conversation")
            genre = shared.get("topic_genre", "casual")
            center = shared.get("topic_center", "group")
            is_goal = shared.get("is_goal_oriented", False)
            continuing = shared.get("topic_continuing", True)
            group_tone = shared.get("group_tone", "neutral")

            parts.append(
                f"Topic: {topic} | Genre: {genre} | Center: {center}\n"
                f"Goal-oriented: {'Yes' if is_goal else 'No'} | "
                f"Status: {'Continuing' if continuing else 'Just changed'}\n"
                f"Group Tone: {group_tone}"
            )

            active_topics = shared.get("active_topics", [])
            if active_topics:
                parts.append("Active Topics:")
                for t in active_topics[:3]:
                    if isinstance(t, dict):
                        name = t.get("name", "")
                        facts = ", ".join(t.get("key_facts", []))
                        pending = ", ".join(t.get("unresolved_questions", []))
                        contributors = ", ".join(t.get("contributors", []))
                        parts.append(
                            f"  • {name}"
                            + (f" — {facts}" if facts else "")
                            + (f" | Open: {pending}" if pending else "")
                            + (f" | Participants: {contributors}" if contributors else "")
                        )

            threads = shared.get("active_threads", [])
            if threads:
                parts.append(f"Open Threads: {', '.join(str(t) for t in threads[:3])}")

            major_events = shared.get("major_events", [])
            if major_events:
                parts.append(f"Notable Moments: {', '.join(str(e) for e in major_events[:3])}")

        # 2. This agent's interest alignment (from LTM)
        if agent_interests:
            high_interest = [i for i in agent_interests if i.get("weight", 0) > 0.6]
            if high_interest:
                interest_str = ", ".join(
                    f"{i['topic']} ({i['weight']:.0%})" for i in high_interest[:3]
                )
                parts.append(f"\n=== YOUR STRONG INTERESTS ===\n{interest_str}")

        # 3. Instruction footer
        parts.append(
            "\n=== YOUR ROLE IN THIS STATE ===\n"
            "Respond from YOUR personality and identity — not as a neutral narrator. "
            "The shared state above is the common backdrop; your CHARACTER determines "
            "HOW you react to it. Stay consistent with your personality, interests, "
            "and any past stances you have taken."
        )

        return "\n".join(parts)

    # -----------------------------------------------------------------------
    # SILENCE DETECTION — Topic Momentum
    # -----------------------------------------------------------------------

    def compute_topic_momentum(self, shared_context: Optional[Dict]) -> float:
        """
        Compute topic momentum score (0.0–1.0) to decide whether an agent
        should spontaneously re-engage during silence.

        High momentum = topic has unresolved threads = agent may speak.
        """
        if not shared_context:
            return 0.0

        score = 0.0

        # Unresolved threads drive momentum
        threads = shared_context.get("active_threads", [])
        score += min(0.4, len(threads) * 0.1)

        # Active topics with open questions
        active_topics = shared_context.get("active_topics", [])
        for t in active_topics:
            if isinstance(t, dict):
                unresolved = t.get("unresolved_questions", [])
                score += min(0.1, len(unresolved) * 0.05)

        # Goal-oriented conversations retain momentum longer
        if shared_context.get("is_goal_oriented"):
            score += 0.2

        # Debate/emotional genres have higher momentum
        genre = shared_context.get("topic_genre", "casual")
        if genre in ("debate", "emotional", "goal-driven"):
            score += 0.15
        elif genre == "casual":
            score += 0.05

        return min(1.0, score)

    # -----------------------------------------------------------------------
    # HELPERS
    # -----------------------------------------------------------------------

    def _clean_json_content(self, content: str) -> str:
        """Extract JSON from LLM output, handling markdown fences and extra text."""
        content = content.strip()

        start = content.find('{')
        end = content.rfind('}')

        if start != -1 and end != -1:
            return content[start:end + 1].strip()

        if content.startswith("```"):
            lines = content.split("\n")
            if lines[0].startswith("```json"):
                return "\n".join(lines[1:-1]).strip()
            return "\n".join(lines[1:-1]).strip()

        return content
