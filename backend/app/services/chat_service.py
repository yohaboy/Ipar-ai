"""
Chat service layer.
Handles business logic for chat operations.
"""
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime

from app.repositories.chat_repository import (
    ChatRepository,
    ChatMessageRepository,
    ChatParticipantRepository
)
from app.repositories.user_repository import UserAgentRepository
from app.models.chat import Chat, ChatType
from app.models.chat_message import ChatMessage
from app.models.chat_participant import ChatParticipant
from app.schemas.chat_schemas import (
    GroupChatCreate,
    ChatMessageCreate,
    ChatResponse,
    ChatDetailResponse,
    ChatMessageResponse,
    ChatParticipantResponse
)
from app.core.exceptions import (
    ChatNotFoundException,
    NotChatMemberException,
    AgentNotOwnedException,
    ValidationException
)
from app.core.constants import PaginationDefaults, ChatLimits


class ChatService:
    """Service for chat operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.chat_repo = ChatRepository(Chat, db)
        self.message_repo = ChatMessageRepository(ChatMessage, db)
        self.participant_repo = ChatParticipantRepository(ChatParticipant, db)
        self.user_agent_repo = UserAgentRepository(db)
    
    async def get_user_chats(
        self,
        user_id: int,
        skip: int = 0,
        limit: int = PaginationDefaults.DEFAULT_LIMIT
    ) -> List[ChatResponse]:
        """
        Get all chats for a user.
        
        Args:
            user_id: User ID
            skip: Pagination offset
            limit: Pagination limit
            
        Returns:
            List of chat responses
        """
        chats = await self.chat_repo.get_user_chats(
            user_id,
            skip=skip,
            limit=limit
        )
        
        return [
            ChatResponse(
                id=chat.id,
                chat_type=chat.chat_type,
                title=chat.title,
                is_active=chat.is_active,
                last_message_at=chat.last_message_at,
                participant_count=len(chat.participants)
            )
            for chat in chats
        ]
    
    async def get_chat_details(
        self,
        chat_id: int,
        user_id: int
    ) -> ChatDetailResponse:
        """
        Get detailed chat information.
        
        Args:
            chat_id: Chat ID
            user_id: User ID (for authorization)
            
        Returns:
            Chat detail response
            
        Raises:
            ChatNotFoundException: If chat not found
            NotChatMemberException: If user is not a member
        """
        chat = await self.chat_repo.get_chat_with_participants(chat_id)
        
        if not chat:
            raise ChatNotFoundException(chat_id)
        
        if chat.user_id != user_id:
            raise NotChatMemberException(chat_id)
        
        participants = [
            ChatParticipantResponse(
                id=p.id,
                chat_id=p.chat_id,
                agent_id=p.agent_id,
                agent_name=p.agent.name,
                agent_gender=p.agent.gender,
                is_online=p.agent.is_online,
                last_seen=p.agent.last_seen
            )
            for p in chat.participants
        ]
        
        return ChatDetailResponse(
            id=chat.id,
            chat_type=chat.chat_type,
            title=chat.title,
            is_active=chat.is_active,
            last_message_at=chat.last_message_at,
            participants=participants
        )
    
    async def create_personal_chat(
        self,
        user_id: int,
        agent_id: int
    ) -> ChatResponse:
        """
        Create or get personal chat with an agent.
        
        Args:
            user_id: User ID
            agent_id: Agent ID
            
        Returns:
            Chat response
            
        Raises:
            AgentNotOwnedException: If user doesn't own the agent
        """
        # Verify user owns the agent
        if not await self.user_agent_repo.user_owns_agent(user_id, agent_id):
            raise AgentNotOwnedException(agent_id)
        
        # Check for existing chat
        existing_chat = await self.chat_repo.get_personal_chat_with_agent(
            user_id,
            agent_id
        )
        
        if existing_chat:
            return ChatResponse(
                id=existing_chat.id,
                chat_type=existing_chat.chat_type,
                title=existing_chat.title,
                is_active=existing_chat.is_active,
                last_message_at=existing_chat.last_message_at,
                participant_count=1
            )
        
        # Create new chat
        agent = await self.user_agent_repo.get_agent(agent_id)
        chat = await self.chat_repo.create(
            user_id=user_id,
            chat_type=ChatType.PERSONAL,
            title=f"Chat with {agent.name}"
        )
        
        # Add participant
        await self.participant_repo.add_participant(chat.id, agent_id)
        await self.db.commit()
        
        return ChatResponse(
            id=chat.id,
            chat_type=chat.chat_type,
            title=chat.title,
            is_active=chat.is_active,
            last_message_at=chat.last_message_at,
            participant_count=1
        )
    
    async def create_group_chat(
        self,
        user_id: int,
        chat_data: GroupChatCreate
    ) -> ChatResponse:
        """
        Create a group chat.
        
        Args:
            user_id: User ID
            chat_data: Group chat creation data
            
        Returns:
            Chat response
            
        Raises:
            ValidationException: If validation fails
            AgentNotOwnedException: If user doesn't own an agent
        """
        # Validate participant count
        if len(chat_data.agent_ids) < ChatLimits.MIN_GROUP_PARTICIPANTS:
            raise ValidationException(
                f"Group chat must have at least {ChatLimits.MIN_GROUP_PARTICIPANTS} participants"
            )
        
        if len(chat_data.agent_ids) > ChatLimits.MAX_PARTICIPANTS:
            raise ValidationException(
                f"Group chat cannot have more than {ChatLimits.MAX_PARTICIPANTS} participants"
            )
        
        # Create chat
        chat = await self.chat_repo.create(
            user_id=user_id,
            chat_type=ChatType.GROUP,
            title=chat_data.title
        )
        
        # Add participants
        participant_count = 0
        for agent_id in chat_data.agent_ids:
            # Verify user owns the agent
            if await self.user_agent_repo.user_owns_agent(user_id, agent_id):
                await self.participant_repo.add_participant(chat.id, agent_id)
                participant_count += 1
        
        await self.db.commit()
        
        return ChatResponse(
            id=chat.id,
            chat_type=chat.chat_type,
            title=chat.title,
            is_active=chat.is_active,
            last_message_at=chat.last_message_at,
            participant_count=participant_count
        )
    
    async def get_chat_messages(
        self,
        chat_id: int,
        user_id: int,
        skip: int = 0,
        limit: int = PaginationDefaults.DEFAULT_LIMIT
    ) -> tuple[List[ChatMessageResponse], int]:
        """
        Get messages for a chat.
        
        Args:
            chat_id: Chat ID
            user_id: User ID (for authorization)
            skip: Pagination offset
            limit: Pagination limit
            
        Returns:
            Tuple of (messages, total_count)
            
        Raises:
            ChatNotFoundException: If chat not found
            NotChatMemberException: If user is not a member
        """
        # Verify access
        if not await self.chat_repo.is_user_member(chat_id, user_id):
            raise NotChatMemberException(chat_id)
        
        # Get messages
        messages = await self.message_repo.get_chat_messages(
            chat_id,
            skip=skip,
            limit=limit
        )
        
        # Get total count
        total = await self.message_repo.count_chat_messages(chat_id)
        
        # Format responses
        formatted = [
            ChatMessageResponse(
                id=msg.id,
                chat_id=msg.chat_id,
                sender_type=msg.sender_type,
                sender_name="You" if msg.sender_type == "user" else msg.sender_agent.name,
                sender_agent_id=msg.sender_agent_id,
                content=msg.content,
                timestamp=msg.timestamp,
                is_read=msg.is_read,
                reply_to_id=msg.reply_to_id,
                replied_to_content=msg.replied_to.content if msg.replied_to else None
            )
            for msg in messages
        ]
        
        return formatted, total
    
    async def send_message(
        self,
        chat_id: int,
        user_id: int,
        message_data: ChatMessageCreate
    ) -> ChatMessageResponse:
        """
        Send a message in a chat.
        
        Args:
            chat_id: Chat ID
            user_id: User ID
            message_data: Message data
            
        Returns:
            Message response
            
        Raises:
            ChatNotFoundException: If chat not found
            NotChatMemberException: If user is not a member
        """
        # Verify access
        if not await self.chat_repo.is_user_member(chat_id, user_id):
            raise NotChatMemberException(chat_id)
        
        # Create message
        message = await self.message_repo.create(
            chat_id=chat_id,
            sender_type="user",
            content=message_data.content,
            reply_to_id=message_data.reply_to_id
        )
        
        # Update chat timestamp
        await self.chat_repo.update_last_message_time(chat_id)
        
        await self.db.commit()
        await self.db.refresh(message, ["replied_to"])
        
        return ChatMessageResponse(
            id=message.id,
            chat_id=message.chat_id,
            sender_type="user",
            sender_name="You",
            content=message.content,
            timestamp=message.timestamp,
            is_read=False,
            reply_to_id=message.reply_to_id,
            replied_to_content=message.replied_to.content if message.replied_to else None
        )
    
    async def get_online_participants(self, chat_id: int) -> List[int]:
        """
        Get IDs of online participants in a chat.
        
        Args:
            chat_id: Chat ID
            
        Returns:
            List of online agent IDs
        """
        participants = await self.participant_repo.get_online_participants(chat_id)
        return [p.agent_id for p in participants]
