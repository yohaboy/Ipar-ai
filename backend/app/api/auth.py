"""Authentication API endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.models.user import User
from app.models.ai_profile import AIProfile, AIGender
from app.models.user_memory import UserMemory
from app.schemas.auth import UserRegister, UserLogin, Token, UserResponse
from app.core.security import (
    get_password_hash,
    verify_password,
    create_access_token,
    get_current_user,
)
from app.moderation.content_moderator import ContentModerator
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserRegister,
    db: AsyncSession = Depends(get_db),
):
    """
    Register a new user with age validation and AI profile setup.
    """
    # Validate user age
    is_valid, error_msg = ContentModerator.validate_user_age(user_data.age)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_msg,
        )
    
    # Validate AI age
    is_valid, error_msg = ContentModerator.validate_ai_age(user_data.ai_age)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_msg,
        )
    
    # Check if user already exists
    result = await db.execute(select(User).where(User.email == user_data.email))
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    
    # Create user
    user = User(
        email=user_data.email,
        hashed_password=get_password_hash(user_data.password),
        age=user_data.age,
    )
    db.add(user)
    await db.flush()  # Flush to get user.id
    
    # Create AI profile
    ai_profile = AIProfile(
        user_id=user.id,
        gender=AIGender(user_data.ai_gender),
        name=user_data.ai_name,
        age=user_data.ai_age,
        personality_archetype="balanced",
        humor_style="playful",
        affection_level=0.3,
        playfulness=0.5,
        emotional_sensitivity=0.6,
    )
    db.add(ai_profile)
    
    # Create user memory
    user_memory = UserMemory(
        user_id=user.id,
        likes={},
        dislikes={},
        traits={},
        conversation_style={},
        intimacy_level=0.0,
        trust_score=0.0,
        aggression_score=0.0,
        rejection_risk=0.15,  # Base rejection risk
        relationship_stage="stranger",
    )
    db.add(user_memory)
    
    await db.commit()
    
    logger.info(f"New user registered: {user.email}, AI: {ai_profile.name} ({ai_profile.gender})")
    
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
