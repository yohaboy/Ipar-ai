"""
Agent Decision Engine - Determines when AI agents should respond.

This is the core intelligence layer that makes agents behave like thoughtful
group participants rather than reactive chatbots.
"""
import re
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.models.chat_message import ChatMessage
from app.models.agent import Agent
from app.core.logging import get_logger

logger = get_logger(__name__)


class AgentDecisionEngine:
    """
    Determines whether an AI agent should respond to a message.
    
    Decision factors:
    1. Direct mention (@agent_name)
    2. Reply to agent's previous message
    3. Topic relevance to agent's expertise
    4. Conversational turn-taking
    5. Recent activity level (anti-spam)
    """
    
    # Configuration
    MENTION_PATTERN = re.compile(r'@(\w+)', re.IGNORECASE)
    MAX_MESSAGES_PER_AGENT_WINDOW = 3  # Max messages in time window
    ACTIVITY_WINDOW_MINUTES = 5  # Time window for activity check
    SPONTANEOUS_RESPONSE_PROBABILITY = 0.15  # 15% chance of spontaneous engagement
    TOPIC_RELEVANCE_THRESHOLD = 0.7  # Threshold for topic-based response
    
    @staticmethod
    def extract_mentions(content: str) -> List[str]:
        """Extract all @mentions from message content."""
        return AgentDecisionEngine.MENTION_PATTERN.findall(content)

    
    @staticmethod
    async def is_directly_mentioned(
        agent: Agent,
        message_content: str
    ) -> bool:
        """Check if agent is explicitly mentioned in message."""
        mentions = AgentDecisionEngine.extract_mentions(message_content)
        agent_name_lower = agent.name.lower()
        
        for mention in mentions:
            if mention.lower() == agent_name_lower:
                return True
        
        return False
    
    @staticmethod
    async def is_reply_to_agent(
        db: AsyncSession,
        agent: Agent,
        reply_to_id: Optional[int]
    ) -> bool:
        """Check if message is a reply to this agent's message."""
        if not reply_to_id:
            return False
        
        query = select(ChatMessage).where(ChatMessage.id == reply_to_id)
        result = await db.execute(query)
        replied_msg = result.scalar_one_or_none()
        
        if not replied_msg:
            return False
        
        return (
            replied_msg.sender_type == "agent" and
            replied_msg.sender_agent_id == agent.id
        )
    
    @staticmethod
    async def check_recent_activity(
        db: AsyncSession,
        agent: Agent,
        chat_id: int
    ) -> Tuple[int, bool]:
        """
        Check agent's recent activity in chat.
        
        Returns:
            Tuple of (message_count, should_throttle)
        """
        cutoff_time = datetime.utcnow() - timedelta(
            minutes=AgentDecisionEngine.ACTIVITY_WINDOW_MINUTES
        )
        
        query = (
            select(ChatMessage)
            .where(
                ChatMessage.chat_id == chat_id,
                ChatMessage.sender_type == "agent",
                ChatMessage.sender_agent_id == agent.id,
                ChatMessage.timestamp >= cutoff_time
            )
        )
        
        result = await db.execute(query)
        recent_messages = result.scalars().all()
        count = len(recent_messages)
        
        should_throttle = count >= AgentDecisionEngine.MAX_MESSAGES_PER_AGENT_WINDOW
        
        return count, should_throttle
    
    @staticmethod
    async def analyze_topic_relevance(
        agent: Agent,
        message_content: str,
        conversation_context: List[Dict]
    ) -> float:
        """
        Analyze if message topic is relevant to agent's expertise/personality.
        
        This is a simplified version. In production, you'd use embeddings
        or LLM-based relevance scoring.
        
        Returns:
            Relevance score (0.0 to 1.0)
        """
        # TODO: Implement proper semantic matching using:
        # - agent.personality_archetype
        # - agent.description
        # - Embeddings or LLM-based relevance scoring
        
        # For now, return moderate relevance for non-empty messages
        # This allows agents to respond based on other factors (mentions, replies, spontaneous)
        if len(message_content.strip()) > 0:
            return 0.5
        
        return 0.0

    
    @staticmethod
    async def should_agent_respond(
        db: AsyncSession,
        agent: Agent,
        message: ChatMessage,
        message_content: str,
        conversation_history: List[Dict],
        chat_type: str
    ) -> Tuple[bool, str]:
        """
        Main decision function: Should this agent respond to this message?
        
        Args:
            db: Database session
            agent: The agent to evaluate
            message: The message object
            message_content: Content of the message
            conversation_history: Recent conversation context
            chat_type: 'personal' or 'group'
            
        Returns:
            Tuple of (should_respond: bool, reason: str)
        """
        # Rule 1: Always respond in personal chats
        if chat_type == "personal":
            return True, "personal_chat"
        
        # Rule 2: Check if agent is offline
        if not agent.is_online:
            logger.debug(f"Agent {agent.name} is offline, will not respond")
            return False, "offline"
        
        # Rule 3: Direct mention - always respond
        if await AgentDecisionEngine.is_directly_mentioned(agent, message_content):
            logger.info(f"Agent {agent.name} mentioned directly")
            return True, "mentioned"
        
        # Rule 4: Reply to agent's message - always respond
        if await AgentDecisionEngine.is_reply_to_agent(db, agent, message.reply_to_id):
            logger.info(f"Message is reply to {agent.name}")
            return True, "replied_to"
        
        # Rule 5: Check recent activity (anti-spam)
        recent_count, should_throttle = await AgentDecisionEngine.check_recent_activity(
            db, agent, message.chat_id
        )
        
        if should_throttle:
            logger.info(
                f"Agent {agent.name} throttled: {recent_count} messages in last "
                f"{AgentDecisionEngine.ACTIVITY_WINDOW_MINUTES} minutes"
            )
            return False, "throttled"
        
        # Rule 6: Topic relevance
        relevance = await AgentDecisionEngine.analyze_topic_relevance(
            agent, message_content, conversation_history
        )
        
        if relevance >= AgentDecisionEngine.TOPIC_RELEVANCE_THRESHOLD:
            logger.info(f"Agent {agent.name} finds topic relevant (score: {relevance:.2f})")
            return True, "relevant_topic"
        
        # Rule 7: Spontaneous engagement (low probability)
        import random
        if random.random() < AgentDecisionEngine.SPONTANEOUS_RESPONSE_PROBABILITY:
            logger.info(f"Agent {agent.name} spontaneously engaging")
            return True, "spontaneous"
        
        # Default: Don't respond
        logger.debug(
            f"Agent {agent.name} not responding (relevance: {relevance:.2f}, "
            f"recent_count: {recent_count})"
        )
        return False, "not_relevant"
    
    @staticmethod
    async def get_conversation_context(
        db: AsyncSession,
        chat_id: int,
        limit: int = 20
    ) -> List[Dict]:
        """
        Get recent conversation context for decision-making.
        
        Returns:
            List of message dicts with sender info and content
        """
        from sqlalchemy.orm import selectinload
        
        query = (
            select(ChatMessage)
            .where(ChatMessage.chat_id == chat_id)
            .order_by(desc(ChatMessage.timestamp))
            .limit(limit)
            .options(selectinload(ChatMessage.sender_agent))
        )
        
        result = await db.execute(query)
        messages = result.scalars().all()
        
        context = []
        for msg in reversed(messages):  # Chronological order
            sender_name = "User" if msg.sender_type == "user" else (
                msg.sender_agent.name if msg.sender_agent else "Agent"
            )
            
            context.append({
                "id": msg.id,
                "sender_type": msg.sender_type,
                "sender_name": sender_name,
                "sender_agent_id": msg.sender_agent_id,
                "content": msg.content,
                "timestamp": msg.timestamp,
                "reply_to_id": msg.reply_to_id
            })
        
        return context


# Singleton instance
decision_engine = AgentDecisionEngine()
