"""User and AI profile API endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime

from app.db.session import get_db
from app.models.user import User
from app.models.ai_profile import AIProfile
from app.models.user_memory import UserMemory
from app.schemas.ai_profile import AIProfileResponse, AIProfileUpdate
from app.schemas.memory import UserMemoryResponse
from app.core.security import get_current_user
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(tags=["user"])


@router.get("/user/memory", response_model=UserMemoryResponse)
async def get_user_memory(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get user memory (what AI has learned about the user)."""
    result = await db.execute(
        select(UserMemory).where(UserMemory.user_id == current_user.id)
    )
    user_memory = result.scalar_one_or_none()
    
    if not user_memory:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User memory not found",
        )
    
    return user_memory


@router.get("/user/last-seen")
async def get_last_seen(
    current_user: User = Depends(get_current_user),
):
    """Get AI last seen status (user's last activity)."""
    time_diff = datetime.utcnow() - current_user.last_seen
    
    if time_diff.total_seconds() < 60:
        status_text = "Online"
    elif time_diff.total_seconds() < 3600:
        minutes = int(time_diff.total_seconds() / 60)
        status_text = f"Last seen {minutes} minute{'s' if minutes > 1 else ''} ago"
    elif time_diff.total_seconds() < 86400:
        hours = int(time_diff.total_seconds() / 3600)
        status_text = f"Last seen {hours} hour{'s' if hours > 1 else ''} ago"
    else:
        days = int(time_diff.total_seconds() / 86400)
        status_text = f"Last seen {days} day{'s' if days > 1 else ''} ago"
    
    return {
        "last_seen": current_user.last_seen,
        "status": status_text,
    }


@router.get("/ai/profile", response_model=AIProfileResponse)
async def get_ai_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get AI profile information."""
    result = await db.execute(
        select(AIProfile).where(AIProfile.user_id == current_user.id)
    )
    ai_profile = result.scalar_one_or_none()
    
    if not ai_profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="AI profile not found",
        )
    
    return ai_profile


@router.post("/ai/profile/update", response_model=AIProfileResponse)
async def update_ai_profile(
    profile_update: AIProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update AI profile (limited fields)."""
    result = await db.execute(
        select(AIProfile).where(AIProfile.user_id == current_user.id)
    )
    ai_profile = result.scalar_one_or_none()
    
    if not ai_profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="AI profile not found",
        )
    
    # Update only provided fields
    update_data = profile_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(ai_profile, field, value)
    
    await db.commit()
    await db.refresh(ai_profile)
    
    logger.info(f"AI profile updated for user {current_user.id}")
    
    return ai_profile
