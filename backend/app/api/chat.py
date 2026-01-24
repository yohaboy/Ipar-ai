"""Chat API endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import select, func, desc
from typing import List

from app.db.session import get_db
from app.models.user import User
from app.models.message import Message, MessageSender
from app.models.ai_profile import AIProfile
from app.models.user_memory import UserMemory
from app.schemas.chat import (
    MessageCreate,
    MessageResponse,
    ChatResponse,
    ChatHistoryResponse,
)
from app.core.security import get_current_user
from app.agents.ai_agent import AIAgent
from app.agents.relationship_engine import RelationshipEngine
from app.memory.memory_manager import MemoryManager
from app.moderation.content_moderator import ContentModerator
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/chat", tags=["chat"])

# Initialize services
ai_agent = AIAgent()
memory_manager = MemoryManager()


async def update_user_memory_background(
    user_id: int,
    user_message: str,
):
    """Background task to update user memory with its own session."""
    from app.db.session import AsyncSessionLocal
    async with AsyncSessionLocal() as db:
        try:
            # Get current memory
            result = await db.execute(
                select(UserMemory).where(UserMemory.user_id == user_id)
            )
            user_memory = result.scalar_one()
            
            # Extract new information
            updated_memory_data = await memory_manager.extract_user_info(
                user_message,
                {
                    "likes": user_memory.likes,
                    "dislikes": user_memory.dislikes,
                    "traits": user_memory.traits,
                    "conversation_style": user_memory.conversation_style,
                },
            )
            
            # Update relationship metrics
            updated_metrics = RelationshipEngine.update_relationship_metrics(
                user_message,
                {
                    "intimacy_level": user_memory.intimacy_level,
                    "trust_score": user_memory.trust_score,
                    "aggression_score": user_memory.aggression_score,
                },
            )
            
            # Update memory in database
            user_memory.likes = updated_memory_data["likes"]
            user_memory.dislikes = updated_memory_data["dislikes"]
            user_memory.traits = updated_memory_data["traits"]
            user_memory.conversation_style = updated_memory_data["conversation_style"]
            user_memory.intimacy_level = updated_metrics["intimacy_level"]
            user_memory.trust_score = updated_metrics["trust_score"]
            user_memory.aggression_score = updated_metrics["aggression_score"]
            user_memory.rejection_risk = updated_metrics["rejection_risk"]
            user_memory.relationship_stage = updated_metrics["relationship_stage"]
            
            await db.commit()
            logger.info(f"Updated memory for user {user_id}: stage={updated_metrics['relationship_stage']}, intimacy={updated_metrics['intimacy_level']:.2f}")
            
        except Exception as e:
            logger.error(f"Error updating user memory: {str(e)}")
            await db.rollback()


@router.post("/message", response_model=ChatResponse)
async def send_message(
    message_data: MessageCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Send a message and get AI response.
    Updates user memory in background.
    """
    user_message_content = message_data.content
    
    # Load AI profile and user memory in one refresh if possible, or using a combined query
    # Using refresh with attributes is efficient when we already have the user object
    await db.refresh(current_user, ["ai_profile", "user_memory"])
    ai_profile = current_user.ai_profile
    user_memory = current_user.user_memory
    
    # Moderate user message
    is_allowed, warning = ContentModerator.moderate_message(
        user_message_content,
        user_memory.intimacy_level,
        user_memory.relationship_stage,
    )
    
    if not is_allowed:
        # Create moderation warning message
        user_msg = Message(
            user_id=current_user.id,
            sender=MessageSender.USER,
            content=user_message_content,
        )
        db.add(user_msg)
        
        ai_msg = Message(
            user_id=current_user.id,
            sender=MessageSender.AI,
            content=warning,
        )
        db.add(ai_msg)
        await db.commit()
        
        return ChatResponse(
            user_message=MessageResponse.model_validate(user_msg),
            ai_message=MessageResponse.model_validate(ai_msg),
        )
    
    # Check for age joke
    age_joke_response = await ai_agent.check_for_age_joke(user_message_content)
    if age_joke_response:
        user_msg = Message(
            user_id=current_user.id,
            sender=MessageSender.USER,
            content=user_message_content,
        )
        db.add(user_msg)
        
        ai_msg = Message(
            user_id=current_user.id,
            sender=MessageSender.AI,
            content=age_joke_response,
        )
        db.add(ai_msg)
        await db.commit()
        
        return ChatResponse(
            user_message=MessageResponse.model_validate(user_msg),
            ai_message=MessageResponse.model_validate(ai_msg),
        )
    
    # Get conversation history
    history_result = await db.execute(
        select(Message)
        .where(Message.user_id == current_user.id)
        .order_by(desc(Message.timestamp))
        .limit(20)
    )
    history = history_result.scalars().all()
    history_list = [
        {"sender": msg.sender.value, "content": msg.content}
        for msg in reversed(history)
    ]
    
    # Handle threading/parent message
    parent_message_content = None
    if message_data.parent_id:
        parent_msg_result = await db.execute(
            select(Message).where(Message.id == message_data.parent_id, Message.user_id == current_user.id)
        )
        parent_msg = parent_msg_result.scalar_one_or_none()
        if parent_msg:
            parent_message_content = parent_msg.content
        else:
            # If parent not found or invalid, we just ignore it for safety
            logger.warning(f"Parent message {message_data.parent_id} not found for user {current_user.id}")

    # Generate AI response
    ai_response_content = await ai_agent.generate_response(
        user_message=user_message_content,
        ai_profile={
            "name": ai_profile.name,
            "age": ai_profile.age,
            "gender": ai_profile.gender.value,
            "personality_archetype": ai_profile.personality_archetype,
            "humor_style": ai_profile.humor_style,
            "affection_level": ai_profile.affection_level,
            "playfulness": ai_profile.playfulness,
            "emotional_sensitivity": ai_profile.emotional_sensitivity,
        },
        user_memory={
            "likes": user_memory.likes,
            "dislikes": user_memory.dislikes,
            "traits": user_memory.traits,
            "conversation_style": user_memory.conversation_style,
            "intimacy_level": user_memory.intimacy_level,
            "trust_score": user_memory.trust_score,
            "aggression_score": user_memory.aggression_score,
            "rejection_risk": user_memory.rejection_risk,
            "relationship_stage": user_memory.relationship_stage,
        },
        conversation_history=history_list,
        parent_message=parent_message_content,
    )
    
    # Save messages
    user_msg = Message(
        user_id=current_user.id,
        sender=MessageSender.USER,
        content=user_message_content,
        parent_id=message_data.parent_id
    )
    db.add(user_msg)
    await db.flush() # Flush to get user_msg.id
    
    ai_msg = Message(
        user_id=current_user.id,
        sender=MessageSender.AI,
        content=ai_response_content,
        parent_id=user_msg.id
    )
    db.add(ai_msg)
    
    await db.commit()
    
    # Schedule memory update in background
    background_tasks.add_task(
        update_user_memory_background,
        current_user.id,
        user_message_content,
    )
    
    logger.info(f"Chat exchange completed for user {current_user.id}")
    
    return ChatResponse(
        user_message=MessageResponse.model_validate(user_msg),
        ai_message=MessageResponse.model_validate(ai_msg),
    )


@router.get("/history", response_model=ChatHistoryResponse)
async def get_chat_history(
    page: int = 1,
    page_size: int = 50,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get paginated chat history.
    """
    # Get total count
    count_result = await db.execute(
        select(func.count(Message.id)).where(Message.user_id == current_user.id)
    )
    total = count_result.scalar()
    
    # Get messages
    offset = (page - 1) * page_size
    messages_result = await db.execute(
        select(Message)
        .where(Message.user_id == current_user.id)
        .order_by(desc(Message.timestamp))
        .limit(page_size)
        .offset(offset)
    )
    messages = messages_result.scalars().all()
    
    return ChatHistoryResponse(
        messages=[MessageResponse.model_validate(msg) for msg in reversed(messages)],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{message_id}/replies", response_model=List[MessageResponse])
async def get_message_replies(
    message_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get all replies to a specific message.
    Used for navigating nested chat threads.
    """
    result = await db.execute(
        select(Message)
        .where(Message.parent_id == message_id, Message.user_id == current_user.id)
        .order_by(Message.timestamp.asc())
    )
    replies = result.scalars().all()
    
    if not replies:
        # Check if the parent message actually exists to return 404 vs empty list
        parent_result = await db.execute(
            select(Message).where(Message.id == message_id, Message.user_id == current_user.id)
        )
        if not parent_result.scalar_one_or_none():
            raise HTTPException(status_code=404, detail="Message not found")
            
    return [MessageResponse.model_validate(reply) for reply in replies]
