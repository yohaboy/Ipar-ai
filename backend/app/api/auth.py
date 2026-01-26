"""Authentication API endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.models.user import User
from app.models.agent import Agent
from app.models.user_agent import UserAgent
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
    Register a new user and link them with their chosen starter agent.
    Initializes the first personal chat room.
    """
    # Check if user already exists
    result = await db.execute(select(User).where(User.email == user_data.email))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    
    # Verify agent exists and is a starter
    agent_result = await db.execute(
        select(Agent).where(Agent.id == user_data.selected_agent_id, Agent.is_starter == True)
    )
    agent = agent_result.scalar_one_or_none()
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Starter agent not found"
        )
    
    # Create user
    user = User(
        email=user_data.email,
        hashed_password=get_password_hash(user_data.password),
        age=user_data.age,
    )
    db.add(user)
    await db.flush()
    
    # Link agent to user
    user_agent = UserAgent(
        user_id=user.id,
        agent_id=agent.id,
        is_primary=True
    )
    db.add(user_agent)
    
    # Create the first personal chat
    chat = Chat(
        user_id=user.id,
        chat_type=ChatType.PERSONAL,
        title=f"Chat with {agent.name}"
    )
    db.add(chat)
    await db.flush()
    
    # Add agent as participant
    participant = ChatParticipant(
        chat_id=chat.id,
        agent_id=agent.id
    )
    db.add(participant)
    
    await db.commit()
    
    logger.info(f"New user registered: {user.email}, paired with agent: {agent.name}")
    
    # Create access token
    access_token = create_access_token(data={"sub": user.id})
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
