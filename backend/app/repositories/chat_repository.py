"""
Chat repository with domain-specific queries.
"""
from typing import List, Optional
from sqlalchemy import select, and_, desc
from sqlalchemy.orm import selectinload
from datetime import datetime

from app.repositories.base import BaseRepository
from app.models.chat import Chat, ChatType
from app.models.chat_participant import ChatParticipant
from app.models.chat_message import ChatMessage
from app.core.constants import PaginationDefaults


class ChatRepository(BaseRepository[Chat]):
    """Repository for Chat model."""
    
    async def get_user_chats(
        self,
        user_id: int,
        *,
        chat_type: Optional[ChatType] = None,
        is_active: bool = True,
        skip: int = 0,
        limit: int = PaginationDefaults.DEFAULT_LIMIT
    ) -> List[Chat]:
        """
        Get all chats for a user.
        
        Args:
            user_id: User ID
            chat_type: Filter by chat type (optional)
            is_active: Filter by active status
            skip: Pagination offset
            limit: Pagination limit
            
        Returns:
            List of chats
        """
        query = (
            select(Chat)
            .where(
                and_(
                    Chat.user_id == user_id,
                    Chat.is_active == is_active
                )
            )
            .options(selectinload(Chat.participants))
            .order_by(desc(Chat.last_message_at))
            .offset(skip)
            .limit(limit)
        )
        
        if chat_type:
            query = query.where(Chat.chat_type == chat_type)
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def get_chat_with_participants(self, chat_id: int) -> Optional[Chat]:
        """
        Get chat with all participants loaded.
        
        Args:
            chat_id: Chat ID
            
        Returns:
            Chat with participants or None
        """
        query = (
            select(Chat)
            .where(Chat.id == chat_id)
            .options(
                selectinload(Chat.participants).selectinload(ChatParticipant.agent)
            )
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def get_personal_chat_with_agent(
        self,
        user_id: int,
        agent_id: int
    ) -> Optional[Chat]:
        """
        Get personal chat between user and agent.
        
        Args:
            user_id: User ID
            agent_id: Agent ID
            
        Returns:
            Chat or None
        """
        query = (
            select(Chat)
            .join(ChatParticipant)
            .where(
                and_(
                    Chat.user_id == user_id,
                    Chat.chat_type == ChatType.PERSONAL,
                    ChatParticipant.agent_id == agent_id
                )
            )
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def update_last_message_time(self, chat_id: int) -> None:
        """
        Update last message timestamp for a chat.
        
        Args:
            chat_id: Chat ID
        """
        await self.update(chat_id, last_message_at=datetime.utcnow())
    
    async def is_user_member(self, chat_id: int, user_id: int) -> bool:
        """
        Check if user is a member of the chat.
        
        Args:
            chat_id: Chat ID
            user_id: User ID
            
        Returns:
            True if user is member, False otherwise
        """
        chat = await self.get_by_id(chat_id)
        return chat is not None and chat.user_id == user_id


class ChatMessageRepository(BaseRepository[ChatMessage]):
    """Repository for ChatMessage model."""
    
    async def get_chat_messages(
        self,
        chat_id: int,
        *,
        skip: int = 0,
        limit: int = PaginationDefaults.DEFAULT_LIMIT,
        before_id: Optional[int] = None,
        after_id: Optional[int] = None
    ) -> List[ChatMessage]:
        """
        Get messages for a chat with pagination.
        
        Args:
            chat_id: Chat ID
            skip: Pagination offset
            limit: Pagination limit
            before_id: Get messages before this ID (cursor pagination)
            after_id: Get messages after this ID (cursor pagination)
            
        Returns:
            List of messages
        """
        query = (
            select(ChatMessage)
            .where(ChatMessage.chat_id == chat_id)
            .options(
                selectinload(ChatMessage.sender_agent),
                selectinload(ChatMessage.replied_to)
            )
            .order_by(desc(ChatMessage.timestamp))
        )
        
        if before_id:
            query = query.where(ChatMessage.id < before_id)
        elif after_id:
            query = query.where(ChatMessage.id > after_id)
        else:
            query = query.offset(skip)
        
        query = query.limit(limit)
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def get_message_thread(
        self,
        message_id: int,
        limit: int = 50
    ) -> List[ChatMessage]:
        """
        Get all replies to a message (thread).
        
        Args:
            message_id: Parent message ID
            limit: Maximum number of replies
            
        Returns:
            List of reply messages
        """
        query = (
            select(ChatMessage)
            .where(ChatMessage.reply_to_id == message_id)
            .options(selectinload(ChatMessage.sender_agent))
            .order_by(ChatMessage.timestamp)
            .limit(limit)
        )
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def count_chat_messages(self, chat_id: int) -> int:
        """
        Count total messages in a chat.
        
        Args:
            chat_id: Chat ID
            
        Returns:
            Message count
        """
        return await self.count(chat_id=chat_id)
    
    async def get_recent_messages_for_context(
        self,
        chat_id: int,
        limit: int = 50
    ) -> List[ChatMessage]:
        """
        Get recent messages for AI context.
        
        Args:
            chat_id: Chat ID
            limit: Number of messages
            
        Returns:
            List of recent messages (oldest first)
        """
        messages = await self.get_chat_messages(
            chat_id,
            limit=limit,
            skip=0
        )
        # Reverse to get oldest first
        return list(reversed(messages))


class ChatParticipantRepository(BaseRepository[ChatParticipant]):
    """Repository for ChatParticipant model."""
    
    async def get_chat_participants(
        self,
        chat_id: int,
        *,
        load_agents: bool = True
    ) -> List[ChatParticipant]:
        """
        Get all participants in a chat.
        
        Args:
            chat_id: Chat ID
            load_agents: Whether to load agent relationships
            
        Returns:
            List of participants
        """
        query = select(ChatParticipant).where(ChatParticipant.chat_id == chat_id)
        
        if load_agents:
            query = query.options(selectinload(ChatParticipant.agent))
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def get_online_participants(self, chat_id: int) -> List[ChatParticipant]:
        """
        Get online participants in a chat.
        
        Args:
            chat_id: Chat ID
            
        Returns:
            List of online participants
        """
        from app.models.agent import Agent
        
        query = (
            select(ChatParticipant)
            .join(Agent)
            .where(
                and_(
                    ChatParticipant.chat_id == chat_id,
                    Agent.is_online == True
                )
            )
            .options(selectinload(ChatParticipant.agent))
        )
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def is_participant(self, chat_id: int, agent_id: int) -> bool:
        """
        Check if agent is a participant in chat.
        
        Args:
            chat_id: Chat ID
            agent_id: Agent ID
            
        Returns:
            True if participant, False otherwise
        """
        return await self.exists(chat_id=chat_id, agent_id=agent_id)
    
    async def add_participant(
        self,
        chat_id: int,
        agent_id: int,
        role: str = "member"
    ) -> ChatParticipant:
        """
        Add a participant to a chat.
        
        Args:
            chat_id: Chat ID
            agent_id: Agent ID
            role: Participant role
            
        Returns:
            Created participant
        """
        return await self.create(
            chat_id=chat_id,
            agent_id=agent_id,
            role=role
        )
    
    async def remove_participant(self, chat_id: int, agent_id: int) -> bool:
        """
        Remove a participant from a chat.
        
        Args:
            chat_id: Chat ID
            agent_id: Agent ID
            
        Returns:
            True if removed, False if not found
        """
        participant = await self.get_by(chat_id=chat_id, agent_id=agent_id)
        if participant:
            return await self.delete(participant.id)
        return False
