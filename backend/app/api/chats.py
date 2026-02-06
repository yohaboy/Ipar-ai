"""Simplified API endpoints for chats and multi-agent conversations."""
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from typing import List, Optional
from datetime import datetime

from app.db.session import get_db
from app.models.user import User
from app.models.agent import Agent
from app.models.chat import Chat, ChatType
from app.models.chat_participant import ChatParticipant
from app.models.chat_message import ChatMessage
from app.schemas.chat_schemas import (
    ChatResponse,
    ChatDetailResponse,
    ChatParticipantResponse,
    ChatMessageCreate,
    ChatMessageResponse,
    ChatMessageListResponse,
    GroupChatCreate,
)
from app.core.security import get_current_user
from app.services.enhanced_websocket_manager import enhanced_manager as manager
from app.services.presence_manager import presence_manager
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/chats", tags=["chats"])


@router.get("", response_model=List[ChatResponse])
async def list_chats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all personal and group chats for the user."""
    query = (
        select(Chat)
        .where(Chat.user_id == current_user.id, Chat.is_active == True)
        .order_by(Chat.last_message_at.desc())
    )
    result = await db.execute(query)
    chats = result.scalars().all()
    
    return [
        ChatResponse(
            id=c.id,
            chat_type=c.chat_type,
            title=c.title,
            is_active=c.is_active,
            last_message_at=c.last_message_at
        ) for c in chats
    ]


@router.get("/{chat_id}", response_model=ChatDetailResponse)
async def get_chat_details(
    chat_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get detailed chat info including participants."""
    query = (
        select(Chat)
        .where(Chat.id == chat_id, Chat.user_id == current_user.id)
        .options(
            selectinload(Chat.participants).selectinload(ChatParticipant.agent)
        )
    )
    result = await db.execute(query)
    chat = result.scalar_one_or_none()
    
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
        
    participants = []
    for p in chat.participants:
        participants.append(ChatParticipantResponse(
            id=p.id,
            chat_id=p.chat_id,
            agent_id=p.agent_id,
            agent_name=p.agent.name,
            agent_gender=p.agent.gender,
            is_online=p.agent.is_online,
            last_seen=p.agent.last_seen
        ))
        
    return ChatDetailResponse(
        id=chat.id,
        chat_type=chat.chat_type,
        title=chat.title,
        is_active=chat.is_active,
        last_message_at=chat.last_message_at,
        participants=participants
    )


@router.post("/group", response_model=ChatResponse)
async def create_group_chat(
    chat_in: GroupChatCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a group chat with multiple agents."""
    chat = Chat(
        user_id=current_user.id, 
        chat_type=ChatType.GROUP, 
        title=chat_in.title
    )
    db.add(chat)
    await db.flush()
    
    # Add participants
    for aid in chat_in.agent_ids:
        # Verify agent exists
        agent_res = await db.execute(select(Agent).where(Agent.id == aid))
        if agent_res.scalar_one_or_none():
            participant = ChatParticipant(chat_id=chat.id, agent_id=aid)
            db.add(participant)
            
    await db.commit()
    await db.refresh(chat)
    
    return ChatResponse(
        id=chat.id,
        chat_type=chat.chat_type,
        title=chat.title,
        is_active=chat.is_active,
        last_message_at=chat.last_message_at
    )


@router.get("/{chat_id}/messages", response_model=ChatMessageListResponse)
async def get_messages(
    chat_id: int,
    limit: int = 50,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get paginated messages for a chat."""
    # Verify ownership
    chat_result = await db.execute(select(Chat).where(Chat.id == chat_id, Chat.user_id == current_user.id))
    if not chat_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Chat not found")
        
    query = (
        select(ChatMessage)
        .where(ChatMessage.chat_id == chat_id)
        .order_by(ChatMessage.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    result = await db.execute(query)
    messages = result.scalars().all()
    
    count_query = select(func.count(ChatMessage.id)).where(ChatMessage.chat_id == chat_id)
    total = (await db.execute(count_query)).scalar()
    
    return ChatMessageListResponse(
        messages=[ChatMessageResponse.model_validate(m) for m in messages],
        total=total,
        has_more=(offset + limit) < total
    )


@router.post("/{chat_id}/messages", response_model=ChatMessageResponse)
async def send_message(
    chat_id: int,
    msg_in: ChatMessageCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Send a message and trigger intelligent AI responses."""
    chat_query = select(Chat).where(Chat.id == chat_id, Chat.user_id == current_user.id)
    chat = (await db.execute(chat_query)).scalar_one_or_none()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
        
    # Report active user activity to Presence System
    presence_manager.report_user_activity(current_user.id)

    # Create user message
    msg = ChatMessage(
        chat_id=chat_id,
        sender_user_id=current_user.id,
        content=msg_in.content
    )
    db.add(msg)
    
    # Update chat timestamp
    chat.last_message_at = datetime.utcnow()
    await db.commit()
    await db.refresh(msg)
    
    # Broadcast via WebSocket
    msg_resp = ChatMessageResponse.model_validate(msg)
    await manager.broadcast_to_chat(
        {"type": "message", "data": msg_resp.model_dump(mode='json')},
        chat_id
    )
    
    # Trigger background AI response generation
    from app.services.agent_orchestrator import agent_orchestrator
    from app.db.session import AsyncSessionLocal
    
    async def run_orchestration(c_id: int, m_id: int):
        async with AsyncSessionLocal() as session:
            await agent_orchestrator.handle_user_message(session, c_id, m_id)

    background_tasks.add_task(run_orchestration, chat_id, msg.id)
    
    return msg_resp
