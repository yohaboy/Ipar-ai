"""Authentication API endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.models.user import User
from app.models.agent import Agent
from app.models.chat import Chat, ChatType
from app.models.chat_participant import ChatParticipant

from app.schemas.auth import UserRegister, UserLogin, Token, UserResponse
from app.core.security import (
    get_password_hash,
    verify_password,
    create_access_token,
    get_current_user,
)
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/auth", tags=["authentication"])
@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserRegister,
    db: AsyncSession = Depends(get_db),
):
    """
    Register a new user and link them with their chosen personal companion.
    Initializes the first personal chat room.
    """
    # Check if user already exists
    result = await db.execute(select(User).where(User.email == user_data.email))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    
    # Fetch all template agents
    templates_result = await db.execute(select(Agent).where(Agent.is_group_agent == True))
    templates = templates_result.scalars().all()
    
    if not templates:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No agent templates found to initialize user account"
        )
    
    # Create user
    user = User(
        email=user_data.email,
        hashed_password=get_password_hash(user_data.password),
        age=user_data.age,
        gender=user_data.gender,
        onboarding_completed=False
    )
    db.add(user)
    await db.flush()
    
    # Create personal copies of all template agents for this user
    personal_agents = []
    selected_personal_agent = None

    for template in templates:
        pa = Agent(
            name=template.name,
            gender=template.gender,
            age=template.age,
            description=template.description,
            is_personal_agent=True,
            is_group_agent=False,
            owner_user_id=user.id,
            category=template.category,
            affection_level=template.affection_level,
            playfulness=template.playfulness,
            emotional_sensitivity=template.emotional_sensitivity,
            humor_level=template.humor_level,
            attachment_level=template.attachment_level,
            personality_archetype=template.personality_archetype,
            humor_style=template.humor_style,
            communication_pace=template.communication_pace,
            base_system_prompt=template.base_system_prompt,
            group_personality_type=template.group_personality_type,
            is_online=True
        )
        db.add(pa)
        personal_agents.append(pa)
        if template.id == user_data.selected_agent_id:
            selected_personal_agent = pa
            
    await db.flush()
    
    # Ensure we matched the selected agent
    if not selected_personal_agent:
        selected_personal_agent = personal_agents[0] # Fallback
    
    # 1. Automatic Personal Chat
    p_chat = Chat(
        user_id=user.id,
        chat_type=ChatType.PERSONAL,
        title=f"Chat with {selected_personal_agent.name}"
    )
    db.add(p_chat)
    await db.flush()
    db.add(ChatParticipant(chat_id=p_chat.id, agent_id=selected_personal_agent.id))
    
    # 2. Automatic Group Chat (Support Circle)
    g_chat = Chat(
        user_id=user.id,
        chat_type=ChatType.GROUP,
        title="AI Support Circle"
    )
    db.add(g_chat)
    await db.flush()
    for pa in personal_agents:
        db.add(ChatParticipant(chat_id=g_chat.id, agent_id=pa.id))
    
    await db.commit()
    
    logger.info(f"New user {user.email} registered. Auto-created personal chat and group chat with {len(personal_agents)} agents.")
    
    # Create access token
    access_token = create_access_token(data={"sub": str(user.id)})
    return Token(access_token=access_token)


@router.post("/login", response_model=Token)
async def login(
    credentials: UserLogin,
    db: AsyncSession = Depends(get_db),
):
    """
    Login user and return JWT token.
    """
    # Find user
    result = await db.execute(select(User).where(User.email == credentials.email))
    user = result.scalar_one_or_none()
    
    if not user or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Update last seen
    from datetime import datetime
    user.last_seen = datetime.utcnow()
    await db.commit()
    
    logger.info(f"User logged in: {user.email}")
    
    # Create access token
    access_token = create_access_token(data={"sub": user.id})
    
    return Token(access_token=access_token)


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
):
    """Get current user information."""
    return current_user
