"""Simplified API endpoints for chats and multi-agent conversations."""
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc, and_
from sqlalchemy.orm import selectinload
from typing import List, Optional
from datetime import datetime

from app.db.session import get_db
from app.models.user import User
from app.models.agent import Agent
from app.models.user_agent import UserAgent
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
from app.agents.ai_agent import AIAgent
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/chats", tags=["chats"])

# Initialize AI agent service
ai_svc = AIAgent()


@router.get("", response_model=List[ChatResponse])
async def list_chats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all personal and group chats for the user."""
    query = (
        select(Chat)
        .where(Chat.user_id == current_user.id, Chat.is_active == True)
        .options(selectinload(Chat.participants))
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
            last_message_at=c.last_message_at,
            participant_count=len(c.participants)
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


@router.post("/personal/{agent_id}", response_model=ChatResponse)
async def get_or_create_personal_chat(
    agent_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get or create a 1:1 chat with a specific agent."""
    # Verify user has this agent
    ua_result = await db.execute(
        select(UserAgent).where(UserAgent.user_id == current_user.id, UserAgent.agent_id == agent_id)
    )
    if not ua_result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Agent not in your collection")

    # Check for existing personal chat
    existing_chat_query = (
        select(Chat)
        .join(ChatParticipant)
        .where(
            Chat.user_id == current_user.id,
            Chat.chat_type == ChatType.PERSONAL,
            ChatParticipant.agent_id == agent_id
        )
    )
    result = await db.execute(existing_chat_query)
    chat = result.scalar_one_or_none()
    
    if not chat:
        agent_result = await db.execute(select(Agent).where(Agent.id == agent_id))
        agent = agent_result.scalar_one()
        
        chat = Chat(user_id=current_user.id, chat_type=ChatType.PERSONAL, title=f"Chat with {agent.name}")
        db.add(chat)
        await db.flush()
        
        participant = ChatParticipant(chat_id=chat.id, agent_id=agent_id)
        db.add(participant)
        await db.commit()
        await db.refresh(chat, ["participants"])
    
    return ChatResponse(
        id=chat.id,
        chat_type=chat.chat_type,
        title=chat.title,
        is_active=chat.is_active,
        last_message_at=chat.last_message_at,
        participant_count=1
    )


@router.post("/group", response_model=ChatResponse)
async def create_group_chat(
    chat_in: GroupChatCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a group chat with multiple agents."""
    chat = Chat(user_id=current_user.id, chat_type=ChatType.GROUP, title=chat_in.title)
    db.add(chat)
    await db.flush()
    
    for aid in chat_in.agent_ids:
        # Verify user has agent
        ua = await db.execute(select(UserAgent).where(UserAgent.user_id == current_user.id, UserAgent.agent_id == aid))
        if ua.scalar_one_or_none():
            participant = ChatParticipant(chat_id=chat.id, agent_id=aid)
            db.add(participant)
            
    await db.commit()
    await db.refresh(chat, ["participants"])
    
    return ChatResponse(
        id=chat.id,
        chat_type=chat.chat_type,
        title=chat.title,
        is_active=chat.is_active,
        last_message_at=chat.last_message_at,
        participant_count=len(chat.participants)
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
        .order_by(ChatMessage.timestamp.desc())
        .limit(limit)
        .offset(offset)
        .options(
            selectinload(ChatMessage.sender_agent),
            selectinload(ChatMessage.replied_to)
        )
    )
    result = await db.execute(query)
    messages = result.scalars().all()
    
    count_query = select(func.count(ChatMessage.id)).where(ChatMessage.chat_id == chat_id)
    total = (await db.execute(count_query)).scalar()
    
    formatted = []
    for m in messages:
        sender_name = "You" if m.sender_type == "user" else m.sender_agent.name
        formatted.append(ChatMessageResponse(
            id=m.id,
            chat_id=m.chat_id,
            sender_type=m.sender_type,
            sender_name=sender_name,
            sender_agent_id=m.sender_agent_id,
            content=m.content,
            timestamp=m.timestamp,
            is_read=m.is_read,
            reply_to_id=m.reply_to_id,
            replied_to_content=m.replied_to.content if m.replied_to else None
        ))
        
    return ChatMessageListResponse(
        messages=formatted,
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
    # Verify ownership
    chat_query = select(Chat).where(Chat.id == chat_id, Chat.user_id == current_user.id)
    chat = (await db.execute(chat_query)).scalar_one_or_none()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
        
    # Create user message
    msg = ChatMessage(
        chat_id=chat_id,
        sender_type="user",
        content=msg_in.content,
        reply_to_id=msg_in.reply_to_id
    )
    db.add(msg)
    
    # Update chat timestamp
    chat.last_message_at = datetime.utcnow()
    await db.commit()
    await db.refresh(msg)
    
    # Get replied to content if any
    replied_to_content = None
    if msg.reply_to_id:
        parent_query = select(ChatMessage.content).where(ChatMessage.id == msg.reply_to_id)
        replied_to_content = (await db.execute(parent_query)).scalar_one_or_none()
    
    # Report activity to presence manager
    from app.services.presence_manager import presence_manager
    presence_manager.report_user_activity(current_user.id)
    
    # Broadcast via WebSocket
    msg_resp = ChatMessageResponse(
        id=msg.id,
        chat_id=chat.id,
        sender_type="user",
        sender_name="You",
        content=msg.content,
        timestamp=msg.timestamp,
        is_read=False,
        reply_to_id=msg.reply_to_id,
        replied_to_content=replied_to_content
    )
    await manager.broadcast_to_chat(
        {"type": "message", "data": msg_resp.model_dump(mode='json')},
        chat_id
    )

    
    # Trigger intelligent AI responses using the conversation manager
    # This will evaluate each agent and decide who should respond
    background_tasks.add_task(
        _generate_intelligent_ai_responses,
        chat_id,
        msg.id,
        msg_in.content
    )
    
    return msg_resp


async def _generate_intelligent_ai_responses(
    chat_id: int,
    message_id: int,
    message_content: str
):
    """
    Background task to generate intelligent AI responses.
    
    Uses the AgentConversationManager to:
    - Evaluate which agents should respond based on context
    - Handle agent-to-agent conversations
    - Manage turn-taking and anti-spam
    """
    from app.db.session import AsyncSessionLocal
    from app.services.agent_conversation_manager import conversation_manager
    
    chat_id = int(chat_id)
    message_id = int(message_id)
    
    try:
        async with AsyncSessionLocal() as db:
            # Load the triggering message
            query = select(ChatMessage).where(ChatMessage.id == message_id)
            result = await db.execute(query)
            triggering_message = result.scalar_one_or_none()
            
            if not triggering_message:
                logger.error(f"Message {message_id} not found")
                return
            
            # Use conversation manager to process and generate responses
            generated_messages = await conversation_manager.process_message_for_agent_responses(
                db,
                chat_id,
                triggering_message,
                message_content
            )
            
            logger.info(
                f"Generated {len(generated_messages)} agent responses for chat {chat_id}"
            )
            
    except Exception as e:
        logger.error(
            f"Error in intelligent AI response generation for chat {chat_id}: {e}",
            exc_info=True
        )


