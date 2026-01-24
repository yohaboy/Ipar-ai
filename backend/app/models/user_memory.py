"""User memory database model for learned preferences and relationship tracking."""
from sqlalchemy import Integer, String, Float, ForeignKey, JSON, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import Dict, List

from app.db.session import Base


class UserMemory(Base):
    """User memory model storing learned information and relationship metrics."""
    
    __tablename__ = "user_memory"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    
    # Learned preferences (stored as JSON)
    likes: Mapped[Dict] = mapped_column(JSON, nullable=False, default=dict)
    dislikes: Mapped[Dict] = mapped_column(JSON, nullable=False, default=dict)
    traits: Mapped[Dict] = mapped_column(JSON, nullable=False, default=dict)
    conversation_style: Mapped[Dict] = mapped_column(JSON, nullable=False, default=dict)
    
    # Relationship metrics (0.0 to 1.0 scale)
    intimacy_level: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    trust_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    aggression_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    rejection_risk: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    
    # Relationship stage
    relationship_stage: Mapped[str] = mapped_column(
        String, 
        nullable=False, 
        default="stranger"
    )  # stranger, acquaintance, friend, close_friend, partner
    
    # Relationship
    user: Mapped["User"] = relationship("User", back_populates="user_memory")
    
    # Constraints
    __table_args__ = (
        CheckConstraint("intimacy_level >= 0.0 AND intimacy_level <= 1.0", name="intimacy_level_range"),
        CheckConstraint("trust_score >= 0.0 AND trust_score <= 1.0", name="trust_score_range"),
        CheckConstraint("aggression_score >= 0.0 AND aggression_score <= 1.0", name="aggression_score_range"),
        CheckConstraint("rejection_risk >= 0.0 AND rejection_risk <= 1.0", name="rejection_risk_range"),
    )
    
    def __repr__(self) -> str:
        return f"<UserMemory(user_id={self.user_id}, stage={self.relationship_stage}, intimacy={self.intimacy_level:.2f})>"
