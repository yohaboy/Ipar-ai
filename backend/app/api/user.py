"""User profile API endpoints."""
from fastapi import APIRouter, Depends
from datetime import datetime

from app.models.user import User
from app.core.security import get_current_user
from app.core.logging import get_logger

from app.schemas.auth import UserResponse

logger = get_logger(__name__)
router = APIRouter(prefix="/user", tags=["user"])

@router.get("/profile", response_model=UserResponse)
async def get_profile(
    current_user: User = Depends(get_current_user),
):
    """
    Get the current user's profile information.
    """
    return current_user
