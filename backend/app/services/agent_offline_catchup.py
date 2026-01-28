"""
Agent Offline Catch-Up Service

Handles agent reconnection logic, allowing agents to:
- Catch up on missed messages
- Decide whether to respond to old discussions
- Avoid spamming with delayed responses
"""
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc
from sqlalchemy.orm import selectinload

from app.models.agent import Agent
from app.models.chat_message import ChatMessage
from app.models.chat_participant import ChatParticipant
from app.models.chat import Chat
from app.services.agent_decision_engine import decision_engine
from app.services.agent_conversation_manager import conversation_manager
from app.core.logging import get_logger

logger = get_logger(__name__)


class AgentOfflineCatchUpService:
    """
    Manages agent reconnection and catch-up behavior.
    
    When an agent comes back online, it should:
    1. Load missed messages
    2. Reconstruct conversation state
    3. Decide if responses are still contextually appropriate
    4. Avoid delayed echo responses
    """
    
    # Configuration
    MAX_OFFLINE_DURATION_FOR_CATCHUP_HOURS = 24  # Don't catch up if offline > 24h
    MAX_MESSAGES_TO_REVIEW = 50  # Max messages to review on reconnect
    CATCHUP_RESPONSE_PROBABILITY = 0.3  # 30% chance to respond to old messages
    MIN_TIME_SINCE_LAST_MESSAGE_MINUTES = 5  # Only respond if discussion is recent
    
    @staticmethod
    async def handle_agent_reconnection(
        db: AsyncSession,
        agent: Agent
    ) -> Dict[str, any]:
        """
        Handle agent coming back online.
        
        Args:
            db: Database session
            agent: The agent that just came online
            
        Returns:
            Dict with catch-up statistics
        """
        logger.info(f"Agent {agent.name} (ID: {agent.id}) reconnecting")
        
        # Calculate offline duration
        offline_duration = None
        if agent.last_seen:
            offline_duration = datetime.utcnow() - agent.last_seen
        
        # Skip catch-up if offline too long
        if offline_duration and offline_duration.total_seconds() > (
            AgentOfflineCatchUpService.MAX_OFFLINE_DURATION_FOR_CATCHUP_HOURS * 3600
        ):
            logger.info(
                f"Agent {agent.name} was offline for {offline_duration}, "
                "skipping catch-up (too long)"
            )
            return {
                "agent_id": agent.id,
                "agent_name": agent.name,
                "offline_duration_seconds": offline_duration.total_seconds(),
                "messages_reviewed": 0,
                "responses_generated": 0,
                "skipped_reason": "offline_too_long"
            }
        
        # Get chats where this agent is a participant
        chats = await AgentOfflineCatchUpService._get_agent_chats(db, agent.id)
        
        total_messages_reviewed = 0
        total_responses_generated = 0
        
        # Process each chat
        for chat in chats:
            stats = await AgentOfflineCatchUpService._process_chat_catchup(
                db,
                agent,
                chat,
                agent.last_seen
            )
            
            total_messages_reviewed += stats["messages_reviewed"]
            total_responses_generated += stats["responses_generated"]
        
        # Update agent status
        agent.is_online = True
        agent.last_seen = datetime.utcnow()
        await db.commit()
        
        logger.info(
            f"Agent {agent.name} catch-up complete: "
            f"{total_messages_reviewed} messages reviewed, "
            f"{total_responses_generated} responses generated"
        )
        
        return {
            "agent_id": agent.id,
            "agent_name": agent.name,
            "offline_duration_seconds": (
                offline_duration.total_seconds() if offline_duration else 0
            ),
            "chats_processed": len(chats),
            "messages_reviewed": total_messages_reviewed,
            "responses_generated": total_responses_generated
        }
    
    @staticmethod
    async def _get_agent_chats(
        db: AsyncSession,
        agent_id: int
    ) -> List[Chat]:
        """Get all chats where agent is a participant."""
        query = (
            select(Chat)
            .join(ChatParticipant)
            .where(
                ChatParticipant.agent_id == agent_id,
                Chat.is_active == True
            )
            .options(
                selectinload(Chat.participants).selectinload(ChatParticipant.agent)
            )
        )
        
        result = await db.execute(query)
        return result.scalars().all()
    
    @staticmethod
    async def _process_chat_catchup(
        db: AsyncSession,
        agent: Agent,
        chat: Chat,
        last_seen: Optional[datetime]
    ) -> Dict[str, int]:
        """
        Process catch-up for a specific chat.
        
        Returns:
            Dict with statistics
        """
        # Get missed messages
        missed_messages = await AgentOfflineCatchUpService._get_missed_messages(
            db,
            chat.id,
            last_seen
        )
        
        if not missed_messages:
            return {"messages_reviewed": 0, "responses_generated": 0}
        
        logger.info(
            f"Agent {agent.name} reviewing {len(missed_messages)} missed messages "
            f"in chat {chat.id}"
        )
        
        responses_generated = 0
        
        # Evaluate each missed message
        for message in missed_messages:
            # Check if this message warrants a response
            should_respond = await AgentOfflineCatchUpService._should_respond_to_old_message(
                db,
                agent,
                message,
                chat
            )
            
            if should_respond:
                logger.info(
                    f"Agent {agent.name} responding to old message {message.id} "
                    f"in chat {chat.id}"
                )
                
                # Generate response using conversation manager
                try:
                    generated = await conversation_manager.process_message_for_agent_responses(
                        db,
                        chat.id,
                        message,
                        message.content
                    )
                    
                    if generated:
                        responses_generated += len(generated)
                        
                except Exception as e:
                    logger.error(
                        f"Error generating catch-up response for agent {agent.name}: {e}",
                        exc_info=True
                    )
        
        return {
            "messages_reviewed": len(missed_messages),
            "responses_generated": responses_generated
        }
    
    @staticmethod
    async def _get_missed_messages(
        db: AsyncSession,
        chat_id: int,
        since: Optional[datetime]
    ) -> List[ChatMessage]:
        """Get messages sent while agent was offline."""
        query = (
            select(ChatMessage)
            .where(ChatMessage.chat_id == chat_id)
            .options(
                selectinload(ChatMessage.sender_agent),
                selectinload(ChatMessage.replied_to)
            )
            .order_by(ChatMessage.timestamp.asc())
            .limit(AgentOfflineCatchUpService.MAX_MESSAGES_TO_REVIEW)
        )
        
        if since:
            query = query.where(ChatMessage.timestamp > since)
        
        result = await db.execute(query)
        return result.scalars().all()
    
    @staticmethod
    async def _should_respond_to_old_message(
        db: AsyncSession,
        agent: Agent,
        message: ChatMessage,
        chat: Chat
    ) -> bool:
        """
        Decide if agent should respond to an old message.
        
        Criteria:
        1. Message is not too old
        2. Agent was directly mentioned or replied to
        3. Discussion is still active (recent messages in thread)
        4. Probabilistic for general messages
        """
        # Check message age
        message_age = datetime.utcnow() - message.timestamp
        
        if message_age.total_seconds() > (
            AgentOfflineCatchUpService.MIN_TIME_SINCE_LAST_MESSAGE_MINUTES * 60
        ):
            # Message is too old, only respond if directly mentioned/replied
            is_mentioned = await decision_engine.is_directly_mentioned(
                agent,
                message.content
            )
            
            is_replied_to = await decision_engine.is_reply_to_agent(
                db,
                agent,
                message.reply_to_id
            )
            
            if not (is_mentioned or is_replied_to):
                logger.debug(
                    f"Message {message.id} too old ({message_age}) and not direct, "
                    "skipping"
                )
                return False
        
        # Check if discussion is still active
        recent_activity = await AgentOfflineCatchUpService._check_recent_activity(
            db,
            chat.id,
            message.id
        )
        
        if not recent_activity:
            logger.debug(f"No recent activity on message {message.id}, skipping")
            return False
        
        # Use decision engine for final determination
        context = await decision_engine.get_conversation_context(db, chat.id)
        
        should_respond, reason = await decision_engine.should_agent_respond(
            db,
            agent,
            message,
            message.content,
            context,
            chat.chat_type
        )
        
        # Apply probability filter for non-direct messages
        if should_respond and reason not in ["mentioned", "replied_to", "personal_chat"]:
            import random
            if random.random() > AgentOfflineCatchUpService.CATCHUP_RESPONSE_PROBABILITY:
                logger.debug(
                    f"Agent {agent.name} skipping catch-up response "
                    "(probability filter)"
                )
                return False
        
        return should_respond
    
    @staticmethod
    async def _check_recent_activity(
        db: AsyncSession,
        chat_id: int,
        message_id: int
    ) -> bool:
        """
        Check if there's been recent activity related to this message.
        
        Returns True if:
        - There are recent replies to this message
        - The conversation thread is still active
        """
        cutoff_time = datetime.utcnow() - timedelta(
            minutes=AgentOfflineCatchUpService.MIN_TIME_SINCE_LAST_MESSAGE_MINUTES
        )
        
        # Check for recent replies to this message
        query = (
            select(ChatMessage)
            .where(
                ChatMessage.chat_id == chat_id,
                ChatMessage.reply_to_id == message_id,
                ChatMessage.timestamp >= cutoff_time
            )
        )
        
        result = await db.execute(query)
        recent_replies = result.scalars().all()
        
        return len(recent_replies) > 0


# Singleton instance
offline_catchup_service = AgentOfflineCatchUpService()
