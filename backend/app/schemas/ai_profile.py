"""AI profile schemas."""
from pydantic import BaseModel, Field


class AIProfileResponse(BaseModel):
    """AI profile response schema."""
    id: int
    gender: str
    name: str
    age: int
    personality_archetype: str
    humor_style: str
    affection_level: float
    playfulness: float
    emotional_sensitivity: float
    
    model_config = {"from_attributes": True}


class AIProfileUpdate(BaseModel):
    """AI profile update schema (admin only)."""
    name: str | None = Field(None, min_length=1, max_length=50)
    personality_archetype: str | None = None
    humor_style: str | None = None
    affection_level: float | None = Field(None, ge=0.0, le=1.0)
    playfulness: float | None = Field(None, ge=0.0, le=1.0)
    emotional_sensitivity: float | None = Field(None, ge=0.0, le=1.0)
