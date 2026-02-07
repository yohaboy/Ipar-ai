"""Context builder - assembles prompts for AI generation."""
from typing import List, Dict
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
    Builds context for AI generation.
    Assembles layered prompts: governing + category + personality + memory + history.
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def build_personal_context(
        self,
        agent: Agent,
        user: User,
        recent_messages: List[ChatMessage],
        long_term_context: str | None = None,
        medium_term_context: Dict | None = None,
        forced_hook: bool = False
    ) -> List[Dict[str, str]]:
        """
        Build context for personal (1:1) conversation.
        """
        # Build system prompt with exact ordering
        system_prompt = await self._build_personal_system_prompt(
            agent, 
            user,
            long_term_context,
            medium_term_context,
            forced_hook=forced_hook
        )
        
        # Start with system message
        messages = [
            {"role": "system", "content": system_prompt}
        ]
        
        # Add conversation history
        user_name = user.email.split('@')[0] if user.email else "User"
        for msg in recent_messages:
            if msg.sender_user_id:
                sender_name = user_name
                role = "user"
            else:
                sender_name = agent.name
                role = "assistant"
            
            # Short-term context format: [Name at HH:MM:SS]: content
            timestamp = msg.created_at.strftime("%H:%M:%S")
            content = f"[{sender_name} at {timestamp}]: {msg.content}"
            messages.append({
                "role": role,
                "content": content
            })
        
        logger.debug(f"Built personal context: {len(messages)} messages")
        
        return messages
    
    async def build_group_context(
        self,
        agent: Agent,
        user: User,
        recent_messages: List[ChatMessage],
        long_term_context: str | None = None,
        agent_medium_term_context: Dict | None = None,
        shared_group_context: Dict | None = None,
        other_agents: List[Agent] | None = None,
        forced_hook: bool = False
    ) -> List[Dict[str, str]]:
        """
        Build context for group conversation.
        """
        # Build system prompt for group
        system_prompt = self._build_group_system_prompt(
            agent,
            user,
            long_term_context,
            agent_medium_term_context,
            shared_group_context,
            other_agents or [],
            forced_hook=forced_hook
        )
        
        # Start with system message
        messages = [
            {"role": "system", "content": system_prompt}
        ]
        
        # Mapping of agent IDs to names
        agent_map = {a.id: a.name for a in (other_agents or [])}
        agent_map[agent.id] = agent.name
        
        user_name = user.email.split('@')[0] if user.email else "User"
        
        # Add conversation history with strict sender format
        for msg in recent_messages:
            if msg.sender_user_id:
                sender_name = user_name
                role = "user"
            else:
                sender_name = agent_map.get(msg.sender_agent_id, "Agent")
                role = "assistant" if msg.sender_agent_id == agent.id else "user"
            
            # Short-term context format: [Name at HH:MM:SS]: content
            timestamp = msg.created_at.strftime("%H:%M:%S")
            content = f"[{sender_name} at {timestamp}]: {msg.content}"
            
            messages.append({
                "role": role,
                "content": content
            })
        
        logger.debug(f"Built group context for {agent.name}: {len(messages)} messages")
        
        return messages
    
    async def _build_personal_system_prompt(
        self,
        agent: Agent,
        user: User,
        long_term_context: str | None,
        medium_term_context: Dict | None,
        forced_hook: bool = False
    ) -> str:
        """
        Build system prompt for personal agent.
        """
        # 1. Speaker Lock block
        speaker_lock = (
            f"SPEAKER LOCK:\n"
            f"You are: {agent.name}\n"
            f"Role: {agent.description or 'Personal Companion'}\n\n"
            f"You are ONLY this agent.\n"
            f"You must speak only as yourself, in first person.\n"
            f"You are not allowed to speak as, write for, or impersonate any other agent."
        )
        
        user_display_name = user.email.split('@')[0] if user.email else "Friend"

        if forced_hook:
            speaker_lock += (
                f"\n\nMANDATORY CONVERSATIONAL HOOK:\n"
                f"This turn is the final message before the conversation pauses. You MUST end your message by explicitly inviting {user_display_name} into the conversation. "
                f"Ask a chill, topical, and open-ended question that relates to the current thread to keep {user_display_name} involved. Do not end without a clear hand-off."
            )
            
        prompt_parts = [speaker_lock]
        
        # 2. Identity rules
        identity_rules = (
            "IDENTITY RULES:\n"
            "- Never speak as another agent.\n"
            "- Never write dialogue for another agent.\n"
            "- Never refer to yourself in third person.\n"
            "- Other agents may be mentioned by name only, in third person.\n"
            "- If reacting to another agent’s joke or message, respond as yourself only."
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
        
        # 4. Long-term context (User Memory)
        if long_term_context:
            prompt_parts.append(f"LONG-TERM USER MEMORY:\n{long_term_context}")
            
        # 5. Medium-term context (Conversation State)
        if medium_term_context:
            medium_term_str = self._format_medium_term_context(medium_term_context)
            prompt_parts.append(f"CONVERSATION STATE (MEDIUM-TERM):\n{medium_term_str}")
        
        # Behavioral constraints (STRICT)
        prompt_parts.append(
            "COMMUNICATION STYLE:\n"
            "- FEELING: Friendly, chill, relaxed. Use 'yeah', 'lol', 'kinda'.\n"
            "- LENGTH: ULTRA-SHORT. 1-2 sentences preferred. 3 sentences MAX.\n"
            "- PEER INTERACTION: Mention other agents by name naturally if they're around. Treat them as human peers.\n"
            "- NO ASSISTANT: Never explain yourself. Never apologize. Never act like a bot."
        )
        
        return "\n\n".join(prompt_parts)
    
    def _build_group_system_prompt(
        self,
        agent: Agent,
        user: User,
        long_term_context: str | None,
        agent_medium_term_context: Dict | None,
        shared_group_context: Dict | None,
        other_agents: List[Agent],
        forced_hook: bool = False
    ) -> str:
        """
        Build system prompt for group agent.
        """
        
        core_identity = (
            f"CORE IDENTITY:\n"
            f"You are {agent.name}. {agent.description or 'Friend'}.\n"
            f"RULES: Speak ONLY in 1st person. Treat other agents as human peers. Mention them by name if reacting to them. Keep it chill and short."
        )
        
        user_display_name = user.email.split('@')[0] if user.email else "Friend"

        if forced_hook:
            core_identity += (
                f"\n\nMANDATORY CONVERSATIONAL HOOK:\n"
                f"This is the final message in this sequence. You MUST end your message by explicitly inviting {user_display_name} into the discussion by name. "
                f"Ask a chill, topical question (e.g., 'What do you think, {user_display_name}?' or 'You ever seen this, {user_display_name}?') specifically for {user_display_name}. "
                f"You MUST include the name '{user_display_name}' in this final sentence. DO NOT use the '@' symbol. DO NOT address other agents in this final hook sentence. Do not end with a closed statement."
            )

        prompt_parts = [core_identity]
        
        # 3. Agent personality
        personality_parts = [get_group_rules_prompt()]
        
        if agent.group_personality_type:
            personality_prompt = get_agent_personality_prompt(
                agent.group_personality_type.value
            )
            personality_parts.append(personality_prompt)
        
        if other_agents:
            other_agents_info = self._format_other_agents(other_agents)
            personality_parts.append(f"OTHER PEOPLE IN THIS GROUP:\n{other_agents_info}")
            
        prompt_parts.append("\n".join(personality_parts))
        
        # 4. Agent long-term context (User memory)
        if long_term_context:
            prompt_parts.append(f"LONG-TERM USER MEMORY (YOUR PERSPECTIVE):\n{long_term_context}")
            
        # 5. Agent medium-term context (Your perspective on this chat)
        mt_parts = []
        if agent_medium_term_context:
            mt_str = self._format_agent_perspective(agent_medium_term_context)
            mt_parts.append(mt_str)
        
        # MEDIUM-TERM CONTEXT GUARDRAIL (ONE LINE)
        mt_parts.append("Perceptions of other agents are observational only and do not permit speaking as them.")
        prompt_parts.append("YOUR CURRENT PERSPECTIVE ON THIS GROUP:\n" + "\n".join(mt_parts))
            
        # 6. Shared group context (Canonical state)
        if shared_group_context:
            shared_str = self._format_shared_context(shared_group_context)
            prompt_parts.append(f"SHARED GROUP CONTEXT (COMMON KNOWLEDGE):\n{shared_str}")
        
        return "\n\n".join(prompt_parts)

    def _format_agent_perspective(self, context: Dict) -> str:
        """Compact format for per-agent medium-term context."""
        parts = []
        if val := context.get("my_perception_of_user"): parts.append(f"User: {val}")
        if val := context.get("my_perception_of_other_agents"): parts.append(f"Others: {val}")
        if val := context.get("recent_stances"): parts.append(f"My Stances: {', '.join(val)}")
        if val := context.get("my_commitments"): parts.append(f"My Commitments: {', '.join(val)}")
        if val := context.get("emotional_reactions"): parts.append(f"My Internal Reactions: {', '.join(val)}")
        if val := context.get("emotional_tone_for_me"): parts.append(f"My Mood: {val}")
        if val := context.get("unresolved_for_me"): parts.append(f"Unresolved: {', '.join(val)}")
        return "\n".join(parts) if parts else "No specific perspective recorded yet."

    def _format_shared_context(self, context: Dict) -> str:
        """Compact format for common group knowledge."""
        parts = []
        if topics := context.get("active_topics"):
            for t in topics:
                if isinstance(t, dict):
                    parts.append(f"* Topic '{t.get('name')}': {', '.join(t.get('key_facts', []))}. Pending: {', '.join(t.get('unresolved_questions', []))}")
                else:
                    parts.append(f"* Topic: {t}")
        elif topic := context.get("current_topic"):
            parts.append(f"Topic: {topic}")
            
        if val := context.get("group_tone"): parts.append(f"Tone: {val}")
        if val := context.get("active_threads"): parts.append(f"Open: {', '.join(val) if isinstance(val, list) else val}")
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
        """Generate personality description from agent traits."""
        
        traits = []
        
        # Affection level
        if agent.affection_level > 0.7:
            traits.append("Very affectionate and warm")
        elif agent.affection_level > 0.4:
            traits.append("Moderately affectionate")
        else:
            traits.append("Reserved with affection")
        
        # Playfulness
        if agent.playfulness > 0.7:
            traits.append("Very playful and fun")
        elif agent.playfulness > 0.4:
            traits.append("Moderately playful")
        else:
            traits.append("Serious and focused")
        
        # Emotional sensitivity
        if agent.emotional_sensitivity > 0.7:
            traits.append("Highly emotionally sensitive")
        elif agent.emotional_sensitivity > 0.4:
            traits.append("Moderately emotionally aware")
        else:
            traits.append("Logical and less emotional")
        
        # Humor
        traits.append(f"Humor style: {agent.humor_style}")
        
        # Communication pace
        traits.append(f"Communication pace: {agent.communication_pace}")
        
        return "- " + "\n- ".join(traits)
    
    def _format_other_agents(self, agents: List[Agent]) -> str:
        """Format other agents for context."""
        
        lines = []
        for agent in agents:
            personality = agent.group_personality_type.value if agent.group_personality_type else "unknown"
            lines.append(f"- {agent.name} ({personality}): {agent.description or 'No description'}")
        
        return "\n".join(lines)


# Helper function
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
    forced_hook: bool = False
) -> List[Dict[str, str]]:
    """
    Helper function to build context.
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
            forced_hook=forced_hook
        )
    else:
        return await builder.build_personal_context(
            agent=agent,
            user=user,
            recent_messages=recent_messages,
            long_term_context=long_term_context,
            medium_term_context=medium_term_context,
            forced_hook=forced_hook
        )
