"""AI Agent Clone model - represents independent instances of base agents."""
from datetime import datetime
from sqlalchemy import Integer, String, Float, Boolean, ForeignKey, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import TYPE_CHECKING

from app.db.session import Base

if TYPE_CHECKING:
    from app.models.agent import Agent
    from app.models.chat_participant import ChatParticipant


class AgentClone(Base):
    """
    AI Agent Clone model.
    Each clone is an independent instance of a base agent with its own presence status.
    Clones can have personality variations and go offline/online independently.
    """
    
    __tablename__ = "agent_clones"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    base_agent_id: Mapped[int] = mapped_column(Integer, ForeignKey("agents.id"), nullable=False, index=True)
    
    # Clone-specific info
    clone_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    clone_description: Mapped[str] = mapped_column(Text, nullable=True)
    
    # Personality variations (overrides base agent if set)
    personality_variation: Mapped[str] = mapped_column(String(200), nullable=True)
    affection_modifier: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)  # -0.3 to +0.3
    playfulness_modifier: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    
    # Presence status
    is_online: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    last_seen: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Response behavior when offline
    auto_respond_when_offline: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    offline_message: Mapped[str] = mapped_column(Text, nullable=True)
    
    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    base_agent: Mapped["Agent"] = relationship("Agent", back_populates="clones")
    chat_participations: Mapped[list["ChatParticipant"]] = relationship("ChatParticipant", back_populates="agent_clone", cascade="all, delete-orphan")
    
    def __repr__(self) -> str:
        status = "online" if self.is_online else f"offline (last seen: {self.last_seen})"
        return f"<AgentClone(id={self.id}, name={self.clone_name}, {status})>"
    
    def get_effective_personality(self) -> dict:
        """Get the effective personality combining base agent and modifiers."""
        base = self.base_agent
        return {
            "name": self.clone_name,
            "personality_archetype": base.personality_archetype,
            "humor_style": base.humor_style,
            "affection_level": max(0.0, min(1.0, base.affection_level + self.affection_modifier)),
            "playfulness": max(0.0, min(1.0, base.playfulness + self.playfulness_modifier)),
            "emotional_sensitivity": base.emotional_sensitivity,
            "variation": self.personality_variation,
        }
