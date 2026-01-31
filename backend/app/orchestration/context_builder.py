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
        memory_context: str | None = None
    ) -> List[Dict[str, str]]:
        """
        Build context for personal (1:1) conversation.
        
        Args:
            agent: Agent model
            user: User model
            recent_messages: Recent conversation messages
            memory_context: Formatted memory string
            
        Returns:
            List of message dicts for LLM API
        """
        # Build system prompt
        system_prompt = self._build_personal_system_prompt(agent, memory_context)
        
        # Start with system message
        messages = [
            {"role": "system", "content": system_prompt}
        ]
        
        # Add conversation history
        for msg in recent_messages:
            role = "user" if msg.sender_user_id else "assistant"
            messages.append({
                "role": role,
                "content": msg.content
            })
        
        logger.debug(f"Built personal context: {len(messages)} messages")
        
        return messages
    
    async def build_group_context(
        self,
        agent: Agent,
        user: User,
        recent_messages: List[ChatMessage],
        memory_context: str | None = None,
        other_agents: List[Agent] | None = None
    ) -> List[Dict[str, str]]:
        """
        Build context for group conversation.
        
        Args:
            agent: Agent model (the one responding)
            user: User model
            recent_messages: Recent group messages
            memory_context: Formatted memory string
            other_agents: Other agents in the group
            
        Returns:
            List of message dicts for LLM API
        """
        # Build system prompt for group
        system_prompt = self._build_group_system_prompt(
            agent,
            memory_context,
            other_agents or []
        )
        
        # Start with system message
        messages = [
            {"role": "system", "content": system_prompt}
        ]
        
        # Add conversation history with sender names
        for msg in recent_messages:
            if msg.sender_user_id:
                # User message
                sender_name = user.email.split('@')[0]  # Simple username
                role = "user"
            else:
                # Agent message
                # Find agent name (could be this agent or another)
                sender_name = "Agent"  # Default
                role = "assistant" if msg.sender_agent_id == agent.id else "user"
            
            content = f"{sender_name}: {msg.content}"
            messages.append({
                "role": role,
                "content": content
            })
        
        logger.debug(f"Built group context for {agent.name}: {len(messages)} messages")
        
        return messages
    
    def _build_personal_system_prompt(
        self,
        agent: Agent,
        memory_context: str | None
    ) -> str:
        """Build system prompt for personal agent."""
        
        # 1. Governing rules
        prompt_parts = [get_governing_prompt()]
        
        # 2. Category-specific rules
        if agent.category == AgentCategory.ROMANTIC:
            prompt_parts.append(get_romantic_prompt())
        elif agent.category == AgentCategory.FRIEND:
            prompt_parts.append(get_friend_prompt())
        elif agent.category == AgentCategory.SUPPORTER:
            prompt_parts.append(get_supporter_prompt())
        
        # 3. Agent personality
        if agent.base_system_prompt:
            prompt_parts.append(f"\nYOUR PERSONALITY:\n{agent.base_system_prompt}")
        else:
            # Generate basic personality description
            personality_desc = self._generate_personality_description(agent)
            prompt_parts.append(f"\nYOUR PERSONALITY:\n{personality_desc}")
        
        # 4. Memory context
        if memory_context:
            prompt_parts.append(f"\nWHAT YOU REMEMBER:\n{memory_context}")
        
        # 5. Current state
        online_status = "online" if agent.is_online else "offline"
        prompt_parts.append(f"\nCURRENT STATUS: You are {online_status}")
        
        return "\n\n".join(prompt_parts)
    
    def _build_group_system_prompt(
        self,
        agent: Agent,
        memory_context: str | None,
        other_agents: List[Agent]
    ) -> str:
        """Build system prompt for group agent."""
        
        # 1. Governing rules
        prompt_parts = [get_governing_prompt()]
        
        # 2. Group rules
        prompt_parts.append(get_group_rules_prompt())
        
        # 3. Agent personality (group-specific)
        if agent.group_personality_type:
            personality_prompt = get_agent_personality_prompt(
                agent.group_personality_type.value
            )
            prompt_parts.append(personality_prompt)
        
        # 4. Other agents info
        if other_agents:
            other_agents_info = self._format_other_agents(other_agents)
            prompt_parts.append(f"\nOTHER PEOPLE IN THIS GROUP:\n{other_agents_info}")
        
        # 5. Memory context
        if memory_context:
            prompt_parts.append(f"\nWHAT YOU REMEMBER:\n{memory_context}")
        
        return "\n\n".join(prompt_parts)
    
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
    memory_context: str | None = None,
    other_agents: List[Agent] | None = None
) -> List[Dict[str, str]]:
    """
    Helper function to build context.
    
    Args:
        db: Database session
        agent: Agent responding
        user: User in conversation
        recent_messages: Recent messages
        is_group: Whether this is a group chat
        memory_context: Memory string
        other_agents: Other agents (for group)
        
    Returns:
        Context messages for LLM
    """
    builder = ContextBuilder(db)
    
    if is_group:
        return await builder.build_group_context(
            agent=agent,
            user=user,
            recent_messages=recent_messages,
            memory_context=memory_context,
            other_agents=other_agents
        )
    else:
        return await builder.build_personal_context(
            agent=agent,
            user=user,
            recent_messages=recent_messages,
            memory_context=memory_context
        )
