"""
Message delivery and receipt tracking service.
Handles delivery receipts, read receipts, and offline message queuing.
"""
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from sqlalchemy.orm import selectinload
from datetime import datetime

from app.models.chat_message import ChatMessage
from app.models.message_receipt import MessageReceipt
from app.models.offline_queue import OfflineMessageQueue
from app.models.chat_participant import ChatParticipant
from app.models.agent import Agent
from app.models.user import User
from app.core.logging import get_logger

logger = get_logger(__name__)


class MessageDeliveryService:
    """
    Service for managing message delivery, receipts, and offline queuing.
    Implements Telegram-like delivery and read receipt logic.
    """
    
    @staticmethod
    async def create_receipts_for_message(
        db: AsyncSession,
        message: ChatMessage,
        chat_id: int
    ) -> List[MessageReceipt]:
        """
        Create delivery receipts for all participants in a chat (except sender).
        
        Args:
            db: Database session
            message: The message that was sent
            chat_id: Chat ID
            
        Returns:
            List of created receipts
        """
        # Get all participants in the chat
        query = (
            select(ChatParticipant)
            .where(ChatParticipant.chat_id == chat_id)
            .options(selectinload(ChatParticipant.agent))
        )
        result = await db.execute(query)
        participants = result.scalars().all()
        
        receipts = []
        for participant in participants:
            # Skip sender
            if message.sender_type == "agent" and participant.agent_id == message.sender_agent_id:
                continue
            if message.sender_type == "user" and participant.user_id:
                # In current schema, we don't track user participants explicitly
                # This would need enhancement for multi-user groups
                continue
            
            # Create receipt
            receipt = MessageReceipt(
                message_id=message.id,
                user_id=participant.user_id,
                agent_id=participant.agent_id
            )
            db.add(receipt)
            receipts.append(receipt)
        
        await db.flush()
        return receipts
    
    @staticmethod
    async def mark_message_delivered(
        db: AsyncSession,
        message_id: int,
        user_id: Optional[int] = None,
        agent_id: Optional[int] = None
    ) -> Optional[MessageReceipt]:
        """
        Mark a message as delivered to a specific participant.
        
        Args:
            db: Database session
            message_id: Message ID
            user_id: User ID (if user)
            agent_id: Agent ID (if agent)
            
        Returns:
            Updated receipt or None
        """
        query = select(MessageReceipt).where(
            MessageReceipt.message_id == message_id
        )
        
        if user_id:
            query = query.where(MessageReceipt.user_id == user_id)
        elif agent_id:
            query = query.where(MessageReceipt.agent_id == agent_id)
        else:
            return None
        
        result = await db.execute(query)
        receipt = result.scalar_one_or_none()
        
        if receipt:
            receipt.mark_delivered()
            await db.flush()
            logger.debug(f"Message {message_id} marked delivered for {'user' if user_id else 'agent'}:{user_id or agent_id}")
        
        return receipt
    
    @staticmethod
    async def mark_message_read(
        db: AsyncSession,
        message_id: int,
        user_id: Optional[int] = None,
        agent_id: Optional[int] = None
    ) -> Optional[MessageReceipt]:
        """
        Mark a message as read by a specific participant.
        
        Args:
            db: Database session
            message_id: Message ID
            user_id: User ID (if user)
            agent_id: Agent ID (if agent)
            
        Returns:
            Updated receipt or None
        """
        query = select(MessageReceipt).where(
            MessageReceipt.message_id == message_id
        )
        
        if user_id:
            query = query.where(MessageReceipt.user_id == user_id)
        elif agent_id:
            query = query.where(MessageReceipt.agent_id == agent_id)
        else:
            return None
        
        result = await db.execute(query)
        receipt = result.scalar_one_or_none()
        
        if receipt:
            receipt.mark_read()
            await db.flush()
            logger.debug(f"Message {message_id} marked read for {'user' if user_id else 'agent'}:{user_id or agent_id}")
        
        return receipt
    
    @staticmethod
    async def mark_multiple_messages_read(
        db: AsyncSession,
        message_ids: List[int],
        user_id: Optional[int] = None,
        agent_id: Optional[int] = None
    ) -> int:
        """
        Mark multiple messages as read.
        
        Returns:
            Number of messages marked as read
        """
        count = 0
        for msg_id in message_ids:
            receipt = await MessageDeliveryService.mark_message_read(
                db, msg_id, user_id, agent_id
            )
            if receipt:
                count += 1
        
        await db.commit()
        return count
    
    @staticmethod
    async def get_message_receipts(
        db: AsyncSession,
        message_id: int
    ) -> List[MessageReceipt]:
        """
        Get all receipts for a message.
        
        Args:
            db: Database session
            message_id: Message ID
            
        Returns:
            List of receipts
        """
        query = (
            select(MessageReceipt)
            .where(MessageReceipt.message_id == message_id)
            .options(
                selectinload(MessageReceipt.user),
                selectinload(MessageReceipt.agent)
            )
        )
        result = await db.execute(query)
        return result.scalars().all()
    
    @staticmethod
    async def queue_message_for_offline_participant(
        db: AsyncSession,
        message_id: int,
        user_id: Optional[int] = None,
        agent_id: Optional[int] = None,
        priority: int = 0
    ) -> OfflineMessageQueue:
        """
        Queue a message for an offline participant.
        
        Args:
            db: Database session
            message_id: Message ID
            user_id: User ID (if user)
            agent_id: Agent ID (if agent)
            priority: Priority level (higher = more important)
            
        Returns:
            Created queue item
        """
        queue_item = OfflineMessageQueue(
            participant_type="user" if user_id else "agent",
            user_id=user_id,
            agent_id=agent_id,
            message_id=message_id,
            priority=priority
        )
        db.add(queue_item)
        await db.flush()
        
        logger.info(f"Queued message {message_id} for offline {'user' if user_id else 'agent'}:{user_id or agent_id}")
        return queue_item
    
    @staticmethod
    async def get_offline_messages(
        db: AsyncSession,
        user_id: Optional[int] = None,
        agent_id: Optional[int] = None,
        limit: int = 100
    ) -> List[OfflineMessageQueue]:
        """
        Get queued offline messages for a participant.
        
        Args:
            db: Database session
            user_id: User ID (if user)
            agent_id: Agent ID (if agent)
            limit: Maximum number of messages to retrieve
            
        Returns:
            List of queued messages
        """
        query = (
            select(OfflineMessageQueue)
            .where(OfflineMessageQueue.delivered == False)
            .options(selectinload(OfflineMessageQueue.message))
            .order_by(
                OfflineMessageQueue.priority.desc(),
                OfflineMessageQueue.queued_at
            )
            .limit(limit)
        )
        
        if user_id:
            query = query.where(OfflineMessageQueue.user_id == user_id)
        elif agent_id:
            query = query.where(OfflineMessageQueue.agent_id == agent_id)
        else:
            return []
        
        result = await db.execute(query)
        return result.scalars().all()
    
    @staticmethod
    async def process_message_delivery(
        db: AsyncSession,
        message: ChatMessage,
        chat_id: int,
        online_participant_ids: List[int]
    ):
        """
        Process message delivery: create receipts and queue for offline participants.
        
        Args:
            db: Database session
            message: The message to deliver
            chat_id: Chat ID
            online_participant_ids: List of online participant IDs (agents)
        """
        # Get all participants
        query = (
            select(ChatParticipant)
            .where(ChatParticipant.chat_id == chat_id)
            .options(selectinload(ChatParticipant.agent))
        )
        result = await db.execute(query)
        participants = result.scalars().all()
        
        for participant in participants:
            # Skip sender
            if message.sender_type == "agent" and participant.agent_id == message.sender_agent_id:
                continue
            
            # Create receipt
            receipt = MessageReceipt(
                message_id=message.id,
                user_id=participant.user_id,
                agent_id=participant.agent_id
            )
            
            # If participant is online, mark as delivered immediately
            if participant.agent_id and participant.agent_id in online_participant_ids:
                receipt.mark_delivered()
            else:
                # Queue for offline delivery
                await MessageDeliveryService.queue_message_for_offline_participant(
                    db,
                    message.id,
                    user_id=participant.user_id,
                    agent_id=participant.agent_id
                )
            
            db.add(receipt)
        
        await db.flush()
    
    @staticmethod
    async def get_unread_count(
        db: AsyncSession,
        chat_id: int,
        user_id: Optional[int] = None,
        agent_id: Optional[int] = None
    ) -> int:
        """
        Get count of unread messages for a participant in a chat.
        
        Args:
            db: Database session
            chat_id: Chat ID
            user_id: User ID (if user)
            agent_id: Agent ID (if agent)
            
        Returns:
            Count of unread messages
        """
        from sqlalchemy import func
        
        query = (
            select(func.count(MessageReceipt.id))
            .join(ChatMessage)
            .where(
                ChatMessage.chat_id == chat_id,
                MessageReceipt.read_at.is_(None)
            )
        )
        
        if user_id:
            query = query.where(MessageReceipt.user_id == user_id)
        elif agent_id:
            query = query.where(MessageReceipt.agent_id == agent_id)
        else:
            return 0
        
        result = await db.execute(query)
        return result.scalar() or 0


# Singleton instance
message_delivery_service = MessageDeliveryService()
