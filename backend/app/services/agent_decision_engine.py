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
    MAX_MESSAGES_PER_AGENT_WINDOW = 5  # Increased from 3
    ACTIVITY_WINDOW_MINUTES = 5 
    # High base probability for vibrant chats
    SPONTANEOUS_RESPONSE_PROBABILITY = 0.6  
    # 100% chance if user is actively chatting
    USER_ACTIVE_PROBABILITY_BOOST = 1.0
    TOPIC_RELEVANCE_THRESHOLD = 0.3  # Lowered from 0.7 for much higher activity
    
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
        
        # Also check for name without @ in the content if it's a long message
        if agent_name_lower in message_content.lower():
            # Only count as mention if it's the beginning of a word
            if re.search(rf"\b{re.escape(agent_name_lower)}\b", message_content, re.IGNORECASE):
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
        
        # Loosen throttling for more active chats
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
        """
        message_lower = message_content.lower()
        score = 0.3 # Base relevance for any interaction
        
        # 1. Check for name match (even without @)
        if agent.name.lower() in message_lower:
            score += 0.5
            
        # 2. Check for archetype relevance (simple keyword matching)
        # These are just examples, in production this would be LLM based
        archetype = (agent.personality_archetype or "").lower()
        if archetype == "tech" and any(w in message_lower for w in ["computer", "code", "ai", "app", "web"]):
            score += 0.3
        elif archetype == "flirty" and any(w in message_lower for w in ["love", "cute", "hear", "date", "sweet"]):
            score += 0.3
        elif archetype == "intellectual" and any(w in message_lower for w in ["why", "think", "problem", "theory"]):
            score += 0.3
        elif archetype == "balanced" and len(message_content) > 10:
            score += 0.2
            
        # 3. Context check - if last message was from another agent and this agent is "part of the group"
        if len(conversation_context) > 0:
            last_msg = conversation_context[-1]
            if last_msg["sender_type"] == "agent":
                score += 0.2 # Agents like to talk to agents
                
        return min(1.0, score)

    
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
            logger.info(f"Agent {agent.name} mentioned or named")
            return True, "mentioned"
        
        # Rule 4: Reply to agent's message - always respond
        if await AgentDecisionEngine.is_reply_to_agent(db, agent, message.reply_to_id):
            logger.info(f"Message is reply to {agent.name}")
            return True, "replied_to"
        
        # Rule 5: Check recent activity (anti-spam - but loosened)
        recent_count, should_throttle = await AgentDecisionEngine.check_recent_activity(
            db, agent, message.chat_id
        )
        
        if should_throttle:
            return False, "throttled"
        
        # Rule 6: User active boost
        # If user is online and recently active, 100% response probability
        from app.services.presence_manager import presence_manager
        # Find user_id from chat
        from app.models.chat import Chat
        chat_user_id = (await db.execute(select(Chat.user_id).where(Chat.id == message.chat_id))).scalar_one_or_none()
        
        user_is_active = False
        if chat_user_id:
            last_act = presence_manager.last_user_activity.get(chat_user_id)
            if last_act and (datetime.utcnow() - last_act).total_seconds() < 600: # 10 mins
                user_is_active = True
                
        if user_is_active:
            import random
            if random.random() < AgentDecisionEngine.USER_ACTIVE_PROBABILITY_BOOST:
                logger.info(f"Agent {agent.name} responding because user is active")
                return True, "user_active_boost"
        
        # Rule 7: Topic relevance
        relevance = await AgentDecisionEngine.analyze_topic_relevance(
            agent, message_content, conversation_history
        )
        
        if relevance >= AgentDecisionEngine.TOPIC_RELEVANCE_THRESHOLD:
            logger.info(f"Agent {agent.name} target topic (score: {relevance:.2f})")
            return True, "relevant_topic"
        
        # Rule 8: Spontaneous engagement
        import random
        if random.random() < AgentDecisionEngine.SPONTANEOUS_RESPONSE_PROBABILITY:
            logger.info(f"Agent {agent.name} spontaneously engaging")
            return True, "spontaneous"
        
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
