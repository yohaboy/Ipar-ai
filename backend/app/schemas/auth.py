"""Authentication schemas for registration and login."""
from pydantic import BaseModel, EmailStr, Field, field_validator
from app.core.config import settings


class UserRegister(BaseModel):
    """User registration request schema."""
    email: EmailStr
    password: str = Field(..., min_length=8)
    age: int = Field(..., ge=settings.MINIMUM_USER_AGE)
    ai_gender: str = Field(..., pattern="^(male|female)$")
    ai_name: str = Field(..., min_length=1, max_length=50)
    ai_age: int = Field(..., ge=settings.MINIMUM_AI_AGE, le=100)
    
    @field_validator("age")
    @classmethod
    def validate_user_age(cls, v: int) -> int:
        """Validate user age is 18+."""
        if v < settings.MINIMUM_USER_AGE:
            raise ValueError(f"You must be at least {settings.MINIMUM_USER_AGE} years old to use this service")
        return v
    
    @field_validator("ai_age")
    @classmethod
    def validate_ai_age(cls, v: int) -> int:
        """Validate AI age is 18+."""
        if v < settings.MINIMUM_AI_AGE:
            raise ValueError(f"AI age must be at least {settings.MINIMUM_AI_AGE}")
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
    
    model_config = {"from_attributes": True}
