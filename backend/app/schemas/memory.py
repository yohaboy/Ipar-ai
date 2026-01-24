"""User memory schemas."""
from pydantic import BaseModel
from typing import Dict


class UserMemoryResponse(BaseModel):
    """User memory response schema."""
    likes: Dict
    dislikes: Dict
    traits: Dict
    conversation_style: Dict
    intimacy_level: float
    trust_score: float
    aggression_score: float
    rejection_risk: float
    relationship_stage: str
    
    model_config = {"from_attributes": True}
