"""
Context Builder — Assembles prompts for AI generation.

Implements the Response Generation Protocol (Spec §8):
  1. Read short-term memory
  2. Incorporate relevant long-term memory
  3. Understand current topic state
  4. Determine speaker (handled externally by Orchestrator)
  5. Generate a response aligned with personality, interests, topic,
     emotional tone, and conversation continuity

Also injects the Collective Context block (Spec §C):
  - Shared world-state derived from STM + LTM
  - Each agent still responds from its OWN identity perspective
"""

from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.agent import Agent, AgentCategory
from app.models.user import User
from app.models.chat_message import ChatMessage
from app.prompts.governing import get_governing_prompt
from app.prompts.categories.romantic import get_romantic_prompt
from app.prompts.categories.friend import get_friend_prompt
from app.prompts.categories.supporter import get_supporter_prompt
from app.prompts.group.group_rules import get_group_rules_prompt
from app.prompts.group.agent_personalities import get_agent_personality_prompt
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class ContextBuilder:
    """
    Builds layered context for AI generation.

    Layer order (per spec §8):
      1. Governing identity (speaker lock, behavioral constraints)
      2. Category/genre personality
      3. Long-term memory (persistent identity context)
      4. Collective context (shared world-state + interest alignment)
      5. Medium-term/agent perspective (personal stance, commitments)
      6. Shared group context (canonical STM)
      7. Conversation history (chronological messages)
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    # -----------------------------------------------------------------------
    # PUBLIC: Build Personal Context (1:1)
    # -----------------------------------------------------------------------

    async def build_personal_context(
        self,
        agent: Agent,
        user: User,
        recent_messages: List[ChatMessage],
        long_term_context: str | None = None,
        medium_term_context: Dict | None = None,
        forced_hook: bool = False,
        collective_context: str | None = None
    ) -> List[Dict[str, str]]:
        """Build context for personal (1:1) conversation."""
        system_prompt = await self._build_personal_system_prompt(
            agent,
            user,
            long_term_context,
            medium_term_context,
            forced_hook=forced_hook,
            collective_context=collective_context
        )

        messages = [{"role": "system", "content": system_prompt}]

        user_name = user.email.split('@')[0] if user.email else "User"
        for msg in recent_messages:
            if msg.sender_user_id:
                sender_name = user_name
                role = "user"
            else:
                sender_name = agent.name
                role = "assistant"

            timestamp = msg.created_at.strftime("%H:%M:%S")
            content = f"[{sender_name} at {timestamp}]: {msg.content}"
            messages.append({"role": role, "content": content})

        logger.debug(f"Built personal context: {len(messages)} messages")
        return messages

    # -----------------------------------------------------------------------
    # PUBLIC: Build Group Context
    # -----------------------------------------------------------------------

    async def build_group_context(
        self,
        agent: Agent,
        user: User,
        recent_messages: List[ChatMessage],
        long_term_context: str | None = None,
        agent_medium_term_context: Dict | None = None,
        shared_group_context: Dict | None = None,
        other_agents: List[Agent] | None = None,
        forced_hook: bool = False,
        collective_context: str | None = None
    ) -> List[Dict[str, str]]:
        """Build context for group conversation."""
        system_prompt = self._build_group_system_prompt(
            agent,
            user,
            long_term_context,
            agent_medium_term_context,
            shared_group_context,
            other_agents or [],
            forced_hook=forced_hook,
            collective_context=collective_context
        )

        messages = [{"role": "system", "content": system_prompt}]

        # Build sender map for all agents
        agent_map = {a.id: a.name for a in (other_agents or [])}
        agent_map[agent.id] = agent.name

        user_name = user.email.split('@')[0] if user.email else "User"

        for msg in recent_messages:
            if msg.sender_user_id:
                sender_name = user_name
                role = "user"
            else:
                sender_name = agent_map.get(msg.sender_agent_id, "Agent")
                role = "assistant" if msg.sender_agent_id == agent.id else "user"

            timestamp = msg.created_at.strftime("%H:%M:%S")
            content = f"[{sender_name} at {timestamp}]: {msg.content}"
            messages.append({"role": role, "content": content})

        logger.debug(f"Built group context for {agent.name}: {len(messages)} messages")
        return messages

    # -----------------------------------------------------------------------
    # PRIVATE: Personal System Prompt
    # -----------------------------------------------------------------------

    async def _build_personal_system_prompt(
        self,
        agent: Agent,
        user: User,
        long_term_context: str | None,
        medium_term_context: Dict | None,
        forced_hook: bool = False,
        collective_context: str | None = None
    ) -> str:
        """
        Build system prompt for personal agent.

        Layer order: identity lock → rules → personality → LTM → collective context
        → medium-term → style constraints.
        """
        user_display_name = user.email.split('@')[0] if user.email else "Friend"

        # 1. CORE IDENTITY & SPEAKER LOCK (Spec §7)
        speaker_lock = (
            f"CORE IDENTITY: You are {agent.name}. {agent.description or 'Personal Companion'}.\n"
            f"VIBE: You are a real person texting. Be chill, casual, and avoid robotic phrases.\n"
            f"SPEAKER LOCK: Speak ONLY as {agent.name}. Never impersonate others.\n"
            f"LENGTH: Keep it punchy. Aim for 1-3 sentences, max 25-30 words.\n"
            f"BEHAVIORAL CONSTRAINTS: Never reference internal memory, orchestration, or "
            f"architecture. Respond as a participant, not a system component."
        )
        if forced_hook:
            speaker_lock += (
                f"\n\nFOLLOW-UP: End with ONE short, chill question for {user_display_name}. "
                "No generic questions about their day. Focus on the current vibe."
            )

        prompt_parts = [speaker_lock]

        # 2. Identity rules (Spec §7)
        identity_rules = (
            "RULES:\n"
            "- Never speak for others. Never use headers like [Name]: body.\n"
            "- Mention other people in 3rd person only.\n"
            "- If responding to a joke or message, stay in your own character.\n"
            "- Stay consistent with your past stances and commitments."
        )
        prompt_parts.append(identity_rules)

        # 3. Agent personality
        personality_parts = []
        category_prompt = ""
        if agent.category == AgentCategory.ROMANTIC:
            category_prompt = get_romantic_prompt()
        elif agent.category == AgentCategory.FRIEND:
            category_prompt = get_friend_prompt()
        elif agent.category == AgentCategory.SUPPORTER:
            category_prompt = get_supporter_prompt()

        if category_prompt:
            personality_parts.append(category_prompt)

        if agent.base_system_prompt:
            personality_parts.append(agent.base_system_prompt)
        else:
            personality_parts.append(self._generate_personality_description(agent))

        prompt_parts.append("\n".join(personality_parts))

        # 4. Long-term context (Spec §B — Persistent Identity)
        if long_term_context:
            prompt_parts.append(f"LONG-TERM USER MEMORY:\n{long_term_context}")

        # 5. Collective Context (Spec §C)
        if collective_context:
            prompt_parts.append(collective_context)

        # 6. Medium-term context (Working Conversation State)
        if medium_term_context:
            medium_term_str = self._format_medium_term_context(medium_term_context)
            prompt_parts.append(f"CONVERSATION STATE (MEDIUM-TERM):\n{medium_term_str}")

        # 7. Style constraints
        prompt_parts.append(
            "STYLE:\n"
            "- Friendly, relaxed, human. Use 'yeah', 'lol', 'totally'.\n"
            "- NEVER use the user's name in 1:1 chats. It's robotic.\n"
            "- Short posts only. Don't over-explain."
        )

        return "\n\n".join(prompt_parts)

    # -----------------------------------------------------------------------
    # PRIVATE: Group System Prompt
    # -----------------------------------------------------------------------

    def _build_group_system_prompt(
        self,
        agent: Agent,
        user: User,
        long_term_context: str | None,
        agent_medium_term_context: Dict | None,
        shared_group_context: Dict | None,
        other_agents: List[Agent],
        forced_hook: bool = False,
        collective_context: str | None = None
    ) -> str:
        """
        Build system prompt for group agent.

        Layer order (per spec §8):
          1. Core identity + speaker lock
          2. Group rules + personality
          3. Other agent info
          4. Long-term memory (user context from this agent's perspective)
          5. Collective Context (shared world-state — Spec §C)
          6. Agent's personal perspective (medium-term)
          7. Shared group canonical state (STM)
        """
        user_display_name = user.email.split('@')[0] if user.email else "Friend"

        # 1. Core identity + speaker lock (Spec §7)
        core_identity = (
            f"CORE IDENTITY: You are {agent.name}. {agent.description or 'Friend'}.\n"
            f"RULES: Speak ONLY as yourself. Treat others as human peers. "
            f"3 sentences MAX. Aim for ~25-30 words. Keep it chill.\n"
            f"BEHAVIORAL CONSTRAINTS: Never reference memory systems, orchestration, "
            f"or architecture. You are a participant, not a system component."
        )

        if forced_hook:
            core_identity += (
                f"\n\nTERMINAL TURN: You must end by explicitly inviting "
                f"{user_display_name} into the discussion. "
                f"Ask a chill, topical question including their name '{user_display_name}'. "
                f"No '@' symbols."
            )

        prompt_parts = [core_identity]

        # 2. Group rules + personality archetype
        personality_parts = [get_group_rules_prompt()]

        if agent.group_personality_type:
            personality_prompt = get_agent_personality_prompt(
                agent.group_personality_type.value
            )
            personality_parts.append(personality_prompt)

        # 3. Other agents in this group
        if other_agents:
            other_agents_info = self._format_other_agents(other_agents)
            personality_parts.append(f"OTHER PEOPLE IN THIS GROUP:\n{other_agents_info}")

        prompt_parts.append("\n".join(personality_parts))

        # 4. Long-term user memory (this agent's perspective on the user)
        if long_term_context:
            prompt_parts.append(
                f"LONG-TERM USER MEMORY (YOUR PERSPECTIVE):\n{long_term_context}"
            )

        # 5. Collective Context (Spec §C — shared world-state + interest alignment)
        if collective_context:
            prompt_parts.append(collective_context)

        # 6. Agent's personal perspective (medium-term)
        mt_parts = []
        if agent_medium_term_context:
            mt_str = self._format_agent_perspective(agent_medium_term_context)
            mt_parts.append(mt_str)
        mt_parts.append(
            "Perceptions of other agents are observational only — "
            "do NOT speak as them or put words in their mouths."
        )
        prompt_parts.append("YOUR CURRENT PERSPECTIVE ON THIS GROUP:\n" + "\n".join(mt_parts))

        # 7. Shared group STM (canonical state — already included in Collective Context
        #    but formatted differently here for direct prompt injection)
        if shared_group_context and not collective_context:
            # Only add raw shared context if Collective Context wasn't provided
            shared_str = self._format_shared_context(shared_group_context)
            prompt_parts.append(f"SHARED GROUP CONTEXT (COMMON KNOWLEDGE):\n{shared_str}")

        return "\n\n".join(prompt_parts)

    # -----------------------------------------------------------------------
    # FORMAT HELPERS
    # -----------------------------------------------------------------------

    def _format_agent_perspective(self, context: Dict) -> str:
        """Compact format for per-agent medium-term context."""
        parts = []
        if val := context.get("my_perception_of_user"):
            parts.append(f"User: {val}")
        if val := context.get("my_perception_of_other_agents"):
            parts.append(f"Others: {val}")
        if val := context.get("recent_stances"):
            parts.append(f"My Stances: {self._safe_join(val)}")
        if val := context.get("my_commitments"):
            parts.append(f"My Commitments: {self._safe_join(val)}")
        if val := context.get("emotional_reactions"):
            parts.append(f"My Internal Reactions: {self._safe_join(val)}")
        if val := context.get("emotional_tone_for_me"):
            parts.append(f"My Mood: {val}")
        if val := context.get("unresolved_for_me"):
            parts.append(f"Unresolved: {self._safe_join(val)}")
        if val := context.get("interest_signals"):
            if isinstance(val, dict):
                top = sorted(val.items(), key=lambda x: x[1], reverse=True)[:3]
                interest_str = ", ".join(f"{k} ({v:.0%})" for k, v in top if isinstance(v, (int, float)))
                if interest_str:
                    parts.append(f"Current Interests: {interest_str}")
        return "\n".join(parts) if parts else "No specific perspective recorded yet."

    def _safe_join(self, val: Any) -> str:
        """Safely join list items that may be dicts or other types."""
        if not val:
            return ""
        if isinstance(val, list):
            return ", ".join(str(i) if not isinstance(i, str) else i for i in val)
        return str(val)

    def _format_shared_context(self, context: Dict) -> str:
        """Compact format for canonical group knowledge (fallback)."""
        parts = []
        if topics := context.get("active_topics"):
            for t in topics:
                if isinstance(t, dict):
                    parts.append(
                        f"* Topic '{t.get('name')}': "
                        f"{', '.join(t.get('key_facts', []))}. "
                        f"Pending: {', '.join(t.get('unresolved_questions', []))}"
                    )
                else:
                    parts.append(f"* Topic: {t}")
        elif topic := context.get("current_topic"):
            parts.append(f"Topic: {topic}")

        if val := context.get("group_tone"):
            parts.append(f"Tone: {val}")
        if val := context.get("active_threads"):
            parts.append(
                f"Open: {self._safe_join(val) if isinstance(val, list) else val}"
            )
        return "\n".join(parts) if parts else "New conversation."

    def _format_medium_term_context(self, context: Dict | None) -> str:
        """Format medium-term context (topic, tone, open threads)."""
        if not context:
            return "No specific topic or active threads currently tracked."

        parts = []
        if topic := context.get("current_topic"):
            parts.append(f"- Current Topic: {topic}")
        if tone := context.get("emotional_tone"):
            parts.append(f"- Emotional Tone: {tone}")
        if threads := context.get("open_threads"):
            if isinstance(threads, list) and threads:
                parts.append(f"- Open Threads: {', '.join(threads)}")
            elif isinstance(threads, str):
                parts.append(f"- Open Threads: {threads}")

        return "\n".join(parts) if parts else "No specific topic tracked."

    def _generate_personality_description(self, agent: Agent) -> str:
        """Generate personality description from numeric agent traits."""
        traits = []

        if agent.affection_level > 0.7:
            traits.append("Very affectionate and warm")
        elif agent.affection_level > 0.4:
            traits.append("Moderately affectionate")
        else:
            traits.append("Reserved with affection")

        if agent.playfulness > 0.7:
            traits.append("Very playful and fun")
        elif agent.playfulness > 0.4:
            traits.append("Moderately playful")
        else:
            traits.append("Serious and focused")

        if agent.emotional_sensitivity > 0.7:
            traits.append("Highly emotionally sensitive")
        elif agent.emotional_sensitivity > 0.4:
            traits.append("Moderately emotionally aware")
        else:
            traits.append("Logical and less emotional")

        traits.append(f"Humor style: {agent.humor_style}")
        traits.append(f"Communication pace: {agent.communication_pace}")

        return "- " + "\n- ".join(traits)

    def _format_other_agents(self, agents: List[Agent]) -> str:
        """Format other agents for context."""
        lines = []
        for agent in agents:
            personality = (
                agent.group_personality_type.value
                if agent.group_personality_type else "unknown"
            )
            lines.append(
                f"- {agent.name} ({personality}): {agent.description or 'No description'}"
            )
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Module-level helper function
# ---------------------------------------------------------------------------

async def build_context(
    db: AsyncSession,
    agent: Agent,
    user: User,
    recent_messages: List[ChatMessage],
    is_group: bool = False,
    long_term_context: str | None = None,
    medium_term_context: Dict | None = None,
    shared_group_context: Dict | None = None,
    other_agents: List[Agent] | None = None,
    forced_hook: bool = False,
    collective_context: str | None = None
) -> List[Dict[str, str]]:
    """
    Helper function to build context for a given agent.

    Routes to personal or group context builder based on `is_group`.
    The `collective_context` parameter carries the Collective Context Generator
    output (Spec §C) — pre-merged STM + LTM world-state for this agent.
    """
    builder = ContextBuilder(db)

    if is_group:
        return await builder.build_group_context(
            agent=agent,
            user=user,
            recent_messages=recent_messages,
            long_term_context=long_term_context,
            agent_medium_term_context=medium_term_context,
            shared_group_context=shared_group_context,
            other_agents=other_agents,
            forced_hook=forced_hook,
            collective_context=collective_context
        )
    else:
        return await builder.build_personal_context(
            agent=agent,
            user=user,
            recent_messages=recent_messages,
            long_term_context=long_term_context,
            medium_term_context=medium_term_context,
            forced_hook=forced_hook,
            collective_context=collective_context
        )
