from typing import Literal
from pydantic import BaseModel, EmailStr, Field, field_validator
from app.core.config import settings
from app.models.agent import AgentCategory

class UserRegister(BaseModel):
    email: EmailStr
    password: str | None = Field(None, min_length=8)
    google_id: str | None = None
    age: int = Field(..., ge=settings.MINIMUM_USER_AGE)
    gender: Literal["male", "female"] = Field(..., description="User's gender (male, female)")
    
    # User selects a starter agent template during registration
    selected_agent_id: int
    
    # User customizes the selected agent
    agent_name: str = Field(..., min_length=1, max_length=100)
    agent_age: int = Field(..., ge=18)
    agent_category: AgentCategory = Field(default=AgentCategory.ROMANTIC)
    
    @field_validator("age")
    @classmethod
    def validate_user_age(cls, v: int) -> int:
        if v < settings.MINIMUM_USER_AGE:
            raise ValueError(f"You must be at least {settings.MINIMUM_USER_AGE} years old to use this service")
        return v
    

class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    """JWT token response schema."""
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    email: str
    age: int
    gender: str
    onboarding_completed: bool = False
    
    model_config = {"from_attributes": True}
