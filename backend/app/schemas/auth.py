"""Authentication schemas for registration and login."""
from pydantic import BaseModel, EmailStr, Field, field_validator
from app.core.config import settings


class UserRegister(BaseModel):
    """User registration request schema."""
    email: EmailStr
    password: str = Field(..., min_length=8)
    age: int = Field(..., ge=settings.MINIMUM_USER_AGE)
    gender: str = Field(..., description="User's gender (male, female, other)")
    
    # User selects a starter agent template during registration
    selected_agent_id: int
    
    @field_validator("age")
    @classmethod
    def validate_user_age(cls, v: int) -> int:
        """Validate user age is 18+."""
        if v < settings.MINIMUM_USER_AGE:
            raise ValueError(f"You must be at least {settings.MINIMUM_USER_AGE} years old to use this service")
        return v


class UserLogin(BaseModel):
    """User login request schema."""
    email: EmailStr
    password: str


class Token(BaseModel):
    """JWT token response schema."""
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    """User response schema."""
    id: int
    email: str
    age: int
    gender: str
    onboarding_completed: bool = False
    
    model_config = {"from_attributes": True}
