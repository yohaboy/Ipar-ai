"""API endpoints for chat rooms and messages."""
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc, and_
from sqlalchemy.orm import selectinload
from typing import List
from datetime import datetime

from app.db.session import get_db
from app.models.user import User
from app.models.chat import Chat, ChatType
from app.models.chat_participant import ChatParticipant, ParticipantType
from app.models.chat_message import ChatMessage
from app.models.agent_clone import AgentClone
from app.schemas.chat_schemas import (
    ChatCreate,
    ChatResponse,
    ChatDetailResponse,
    ChatParticipantResponse,
    ChatMessageCreate,
    ChatMessageResponse,
    ChatMessageListResponse,
)
from app.core.security import get_current_user
from app.services.websocket_manager import manager
from app.services.redis_service import redis_service
from app.agents.ai_agent import AIAgent
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/chats", tags=["chats"])

# Initialize AI agent
ai_agent = AIAgent()


# ============= Chat Room Endpoints =============

@router.post("", response_model=ChatDetailResponse, status_code=status.HTTP_201_CREATED)
async def create_chat(
    chat_data: ChatCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new chat room.
    Automatically adds the current user and specified participants.
    """
    # Create chat
    chat = Chat(
        chat_type=ChatType(chat_data.chat_type),
        title=chat_data.title,
    )
    db.add(chat)
    await db.flush()  # Get chat.id
    
    # Add current user as participant
    user_participant = ChatParticipant(
        chat_id=chat.id,
        participant_type=ParticipantType.USER,
        user_id=current_user.id,
    )
    db.add(user_participant)
    
    # Add other user participants
    for user_id in chat_data.participant_user_ids or []:
        if user_id != current_user.id:  # Avoid duplicates
            participant = ChatParticipant(
                chat_id=chat.id,
                participant_type=ParticipantType.USER,
                user_id=user_id,
            )
            db.add(participant)
    
    # Add AI clone participants
    for clone_id in chat_data.participant_clone_ids or []:
        # Verify clone exists
        clone_result = await db.execute(
            select(AgentClone).where(AgentClone.id == clone_id)
        )
        if clone_result.scalar_one_or_none():
            participant = ChatParticipant(
                chat_id=chat.id,
                participant_type=ParticipantType.AI_CLONE,
                agent_clone_id=clone_id,
            )
            db.add(participant)
    
    await db.commit()
    
    # Reload with participants
    await db.refresh(chat, ["participants"])
    
    # Prepare response
    response = ChatDetailResponse(
        id=chat.id,
        chat_type=chat.chat_type.value,
        title=chat.title,
        is_active=chat.is_active,
        created_at=chat.created_at,
        updated_at=chat.updated_at,
        last_message_at=chat.last_message_at,
        participant_count=len(chat.participants),
        participants=await _format_participants(chat.participants, db),
    )
    
    logger.info(f"User {current_user.id} created chat {chat.id}")
    return response


@router.get("", response_model=List[ChatResponse])
async def list_user_chats(
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    List all chats where the current user is a participant.
    Ordered by last message time (most recent first).
    """
    result = await db.execute(
        select(Chat)
        .join(ChatParticipant)
        .where(
            and_(
                ChatParticipant.user_id == current_user.id,
                ChatParticipant.is_active == True,
                Chat.is_active == True,
            )
        )
        .order_by(desc(Chat.last_message_at))
        .offset(skip)
        .limit(limit)
    )
    chats = result.scalars().all()
    
    # Format response with participant counts
    response = []
    for chat in chats:
        await db.refresh(chat, ["participants"])
        response.append(ChatResponse(
            id=chat.id,
            chat_type=chat.chat_type.value,
            title=chat.title,
            is_active=chat.is_active,
            created_at=chat.created_at,
            updated_at=chat.updated_at,
            last_message_at=chat.last_message_at,
            participant_count=len(chat.participants),
        ))
    
    return response


@router.get("/{chat_id}", response_model=ChatDetailResponse)
async def get_chat(
    chat_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get detailed information about a specific chat.
    """
    # Verify user is participant
    await _verify_chat_participant(db, chat_id, current_user.id)
    
    result = await db.execute(
        select(Chat)
        .where(Chat.id == chat_id)
        .options(selectinload(Chat.participants))
    )
    chat = result.scalar_one_or_none()
    
    if not chat:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat not found"
        )
    
    return ChatDetailResponse(
        id=chat.id,
        chat_type=chat.chat_type.value,
        title=chat.title,
        is_active=chat.is_active,
        created_at=chat.created_at,
        updated_at=chat.updated_at,
        last_message_at=chat.last_message_at,
        participant_count=len(chat.participants),
        participants=await _format_participants(chat.participants, db),
    )


# ============= Message Endpoints =============

@router.get("/{chat_id}/messages", response_model=ChatMessageListResponse)
async def get_chat_messages(
    chat_id: int,
    page: int = 1,
    page_size: int = 50,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get paginated messages for a chat.
    Uses cursor-based pagination for efficiency.
    Messages are returned in chronological order (oldest first).
    """
    # Verify user is participant
    await _verify_chat_participant(db, chat_id, current_user.id)
    
    # Check cache first
    if page == 1:
        cached = await redis_service.get_cached_messages(chat_id)
        if cached:
            return ChatMessageListResponse(
                messages=[ChatMessageResponse(**msg) for msg in cached],
                total=len(cached),
                page=1,
                page_size=page_size,
                has_more=False,
            )
    
    # Get total count
    count_result = await db.execute(
        select(func.count(ChatMessage.id)).where(ChatMessage.chat_id == chat_id)
    )
    total = count_result.scalar()
    
    # Get messages with pagination
    offset = (page - 1) * page_size
    messages_result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.chat_id == chat_id)
        .order_by(desc(ChatMessage.timestamp))  # Most recent first for pagination
        .limit(page_size)
        .offset(offset)
        .options(selectinload(ChatMessage.sender))
    )
    messages = messages_result.scalars().all()
    
    # Format messages with sender info
    formatted_messages = []
    for msg in reversed(messages):  # Reverse to chronological order
        sender_info = await _get_sender_info(msg.sender, db)
        formatted_messages.append(ChatMessageResponse(
            id=msg.id,
            chat_id=msg.chat_id,
            sender_participant_id=msg.sender_participant_id,
            content=msg.content,
            timestamp=msg.timestamp,
            is_edited=msg.is_edited,
            edited_at=msg.edited_at,
            parent_message_id=msg.parent_message_id,
            is_delivered=msg.is_delivered,
            sender_type=sender_info["type"],
            sender_name=sender_info["name"],
        ))
    
    # Cache first page
    if page == 1 and formatted_messages:
        await redis_service.cache_recent_messages(
            chat_id,
            [msg.model_dump() for msg in formatted_messages]
        )
    
    has_more = (offset + len(messages)) < total
    
    return ChatMessageListResponse(
        messages=formatted_messages,
        total=total,
        page=page,
        page_size=page_size,
        has_more=has_more,
    )


@router.post("/{chat_id}/messages", response_model=ChatMessageResponse, status_code=status.HTTP_201_CREATED)
async def send_message(
    chat_id: int,
    message_data: ChatMessageCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Send a message in a chat.
    Triggers AI responses from online clones and broadcasts via WebSocket.
    """
    # Verify user is participant and get participant ID
    participant = await _verify_chat_participant(db, chat_id, current_user.id)
    
    # Create user message
    user_message = ChatMessage(
        chat_id=chat_id,
        sender_participant_id=participant.id,
        content=message_data.content,
        parent_message_id=message_data.parent_message_id,
    )
    db.add(user_message)
    await db.flush()
    
    # Update chat's last_message_at
    chat_result = await db.execute(select(Chat).where(Chat.id == chat_id))
    chat = chat_result.scalar_one()
    chat.last_message_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(user_message)
    
    # Invalidate cache
    await redis_service.invalidate_chat_cache(chat_id)
    
    # Format response
    sender_info = await _get_sender_info(participant, db)
    response = ChatMessageResponse(
        id=user_message.id,
        chat_id=user_message.chat_id,
        sender_participant_id=user_message.sender_participant_id,
        content=user_message.content,
        timestamp=user_message.timestamp,
        is_edited=user_message.is_edited,
        edited_at=user_message.edited_at,
        parent_message_id=user_message.parent_message_id,
        is_delivered=user_message.is_delivered,
        sender_type=sender_info["type"],
        sender_name=sender_info["name"],
    )
    
    # Broadcast to WebSocket clients
    await manager.broadcast_to_chat(
        {
            "type": "message",
            "data": response.model_dump(),
        },
        chat_id,
    )
    
    # Trigger AI responses in background
    background_tasks.add_task(
        _generate_ai_responses,
        chat_id,
        user_message.id,
        message_data.content,
    )
    
    logger.info(f"User {current_user.id} sent message {user_message.id} in chat {chat_id}")
    return response


# ============= Helper Functions =============

async def _verify_chat_participant(db: AsyncSession, chat_id: int, user_id: int) -> ChatParticipant:
    """Verify user is a participant in the chat."""
    result = await db.execute(
        select(ChatParticipant).where(
            and_(
                ChatParticipant.chat_id == chat_id,
                ChatParticipant.user_id == user_id,
                ChatParticipant.is_active == True,
            )
        )
    )
    participant = result.scalar_one_or_none()
    
    if not participant:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not a participant in this chat"
        )
    
    return participant


async def _format_participants(participants: List[ChatParticipant], db: AsyncSession) -> List[ChatParticipantResponse]:
    """Format participants with presence info."""
    formatted = []
    
    for p in participants:
        response = ChatParticipantResponse(
            id=p.id,
            chat_id=p.chat_id,
            participant_type=p.participant_type.value,
            user_id=p.user_id,
            agent_clone_id=p.agent_clone_id,
            display_name=p.display_name,
            joined_at=p.joined_at,
            is_active=p.is_active,
        )
        
        # Add presence info for AI clones
        if p.participant_type == ParticipantType.AI_CLONE and p.agent_clone_id:
            # Check cache first
            cached_presence = await redis_service.get_clone_presence(p.agent_clone_id)
            if cached_presence:
                response.is_online = cached_presence["is_online"]
                response.last_seen = cached_presence["last_seen"]
            else:
                # Fetch from DB
                await db.refresh(p, ["agent_clone"])
                if p.agent_clone:
                    response.is_online = p.agent_clone.is_online
                    response.last_seen = p.agent_clone.last_seen
        
        formatted.append(response)
    
    return formatted


async def _get_sender_info(participant: ChatParticipant, db: AsyncSession) -> dict:
    """Get sender type and name."""
    if participant.participant_type == ParticipantType.USER:
        await db.refresh(participant, ["user"])
        return {
            "type": "user",
            "name": participant.user.email if participant.user else "Unknown User",
        }
    else:
        await db.refresh(participant, ["agent_clone"])
        return {
            "type": "ai_clone",
            "name": participant.agent_clone.clone_name if participant.agent_clone else "Unknown AI",
        }


async def _generate_ai_responses(chat_id: int, user_message_id: int, user_message_content: str):
    """
    Background task to generate AI responses from online clones.
    """
    from app.db.session import AsyncSessionLocal
    
    async with AsyncSessionLocal() as db:
        try:
            # Get all AI clone participants in this chat
            result = await db.execute(
                select(ChatParticipant)
                .where(
                    and_(
                        ChatParticipant.chat_id == chat_id,
                        ChatParticipant.participant_type == ParticipantType.AI_CLONE,
                        ChatParticipant.is_active == True,
                    )
                )
                .options(selectinload(ChatParticipant.agent_clone))
            )
            ai_participants = result.scalars().all()
            
            for participant in ai_participants:
                clone = participant.agent_clone
                
                if not clone:
                    continue
                
                # Only respond if online
                if not clone.is_online:
                    logger.debug(f"Clone {clone.id} is offline, skipping response")
                    continue
                
                # Load base agent
                await db.refresh(clone, ["base_agent"])
                
                # Get effective personality
                personality = clone.get_effective_personality()
                
                # Generate AI response (simplified - you'd use your existing AI logic)
                try:
                    ai_response_content = await ai_agent.generate_response(
                        user_message=user_message_content,
                        ai_profile=personality,
                        user_memory={},  # Simplified
                        conversation_history=[],  # Could fetch recent history
                    )
                    
                    # Create AI message
                    ai_message = ChatMessage(
                        chat_id=chat_id,
                        sender_participant_id=participant.id,
                        content=ai_response_content,
                        parent_message_id=user_message_id,
                    )
                    db.add(ai_message)
                    await db.flush()
                    
                    # Update chat timestamp
                    chat_result = await db.execute(select(Chat).where(Chat.id == chat_id))
                    chat = chat_result.scalar_one()
                    chat.last_message_at = datetime.utcnow()
                    
                    await db.commit()
                    await db.refresh(ai_message)
                    
                    # Invalidate cache
                    await redis_service.invalidate_chat_cache(chat_id)
                    
                    # Broadcast AI response
                    sender_info = await _get_sender_info(participant, db)
                    response = ChatMessageResponse(
                        id=ai_message.id,
                        chat_id=ai_message.chat_id,
                        sender_participant_id=ai_message.sender_participant_id,
                        content=ai_message.content,
                        timestamp=ai_message.timestamp,
                        is_edited=ai_message.is_edited,
                        edited_at=ai_message.edited_at,
                        parent_message_id=ai_message.parent_message_id,
                        is_delivered=ai_message.is_delivered,
                        sender_type=sender_info["type"],
                        sender_name=sender_info["name"],
                    )
                    
                    await manager.broadcast_to_chat(
                        {
                            "type": "message",
                            "data": response.model_dump(),
                        },
                        chat_id,
                    )
                    
                    logger.info(f"Clone {clone.id} responded in chat {chat_id}")
                
                except Exception as e:
                    logger.error(f"Error generating AI response from clone {clone.id}: {e}")
        
        except Exception as e:
            logger.error(f"Error in AI response generation: {e}")
