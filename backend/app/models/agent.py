"""AI Agent base model - represents the core AI personality."""
from datetime import datetime
from sqlalchemy import Integer, String, Float, Text, DateTime, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import TYPE_CHECKING

from app.db.session import Base

if TYPE_CHECKING:
    from app.models.agent_clone import AgentClone


class Agent(Base):
    """
    Base AI Agent model.
    Represents the core AI personality that can be cloned.
    """
    
    __tablename__ = "agents"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    
    # Core personality traits (0.0 to 1.0 scale)
    personality_archetype: Mapped[str] = mapped_column(String(50), nullable=False, default="balanced")
    humor_style: Mapped[str] = mapped_column(String(50), nullable=False, default="playful")
    affection_level: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    playfulness: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    emotional_sensitivity: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    
    # System prompt for AI generation
    system_prompt: Mapped[str] = mapped_column(Text, nullable=True)
    
    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    clones: Mapped[list["AgentClone"]] = relationship("AgentClone", back_populates="base_agent", cascade="all, delete-orphan")
    
    # Constraints
    __table_args__ = (
        CheckConstraint("affection_level >= 0.0 AND affection_level <= 1.0", name="agent_affection_range"),
        CheckConstraint("playfulness >= 0.0 AND playfulness <= 1.0", name="agent_playfulness_range"),
        CheckConstraint("emotional_sensitivity >= 0.0 AND emotional_sensitivity <= 1.0", name="agent_sensitivity_range"),
    )
    
    def __repr__(self) -> str:
        return f"<Agent(id={self.id}, name={self.name})>"
