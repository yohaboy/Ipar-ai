"""Memory models - for agent learning and personality evolution."""
from datetime import datetime
from typing import TYPE_CHECKING
from sqlalchemy import Integer, String, Float, DateTime, ForeignKey, Text, Enum as SQLEnum, ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from app.db.base_class import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.agent import Agent


class MemoryType(str, enum.Enum):
    """Types of long-term memories."""
    FACT = "FACT"
    PREFERENCE = "PREFERENCE"
    EMOTIONAL_PATTERN = "EMOTIONAL_PATTERN"
    DISCUSSION_THEME = "DISCUSSION_THEME"
    RECURRING_DISAGREEMENT = "RECURRING_DISAGREEMENT"
    AGENT_INTEREST = "AGENT_INTEREST"


class LongTermMemory(Base):
    """
    Long-term memory storage for agents.
    Stores facts, preferences, and patterns about users.
    """
    __tablename__ = "long_term_memories"

    # Primary fields
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    agent_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Memory content
    memory_type: Mapped[MemoryType] = mapped_column(
        SQLEnum(MemoryType),
        nullable=False,
        index=True
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Confidence and reinforcement
    confidence: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)  # 0.0 to 1.0
    reinforcement_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    last_reinforced: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="long_term_memories")
    agent: Mapped["Agent"] = relationship("Agent", back_populates="long_term_memories")

    def __repr__(self) -> str:
        return f"<LongTermMemory {self.id} type={self.memory_type.value} confidence={self.confidence:.2f}>"


class EpisodicMemory(Base):
    """
    Episodic memory storage for important moments.
    Stores significant events and emotional milestones.
    """
    __tablename__ = "episodic_memories"

    # Primary fields
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    agent_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Event details
    event_summary: Mapped[str] = mapped_column(Text, nullable=False)
    emotional_impact: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)  # -1.0 to 1.0
    importance_score: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)  # 0.0 to 1.0
    
    # Related messages (stored as array of IDs)
    related_message_ids: Mapped[list[int] | None] = mapped_column(ARRAY(Integer), nullable=True)
    
    # Timestamps
    occurred_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="episodic_memories")
    agent: Mapped["Agent"] = relationship("Agent", back_populates="episodic_memories")

    def __repr__(self) -> str:
        return f"<EpisodicMemory {self.id} importance={self.importance_score:.2f}>"


class PersonalitySnapshot(Base):
    """
    Personality trait snapshots over time.
    Tracks how agent personality evolves.
    """
    __tablename__ = "personality_snapshots"

    # Primary fields
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    agent_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Trait values (0.0 to 1.0)
    affection_level: Mapped[float] = mapped_column(Float, nullable=False)
    playfulness: Mapped[float] = mapped_column(Float, nullable=False)
    emotional_sensitivity: Mapped[float] = mapped_column(Float, nullable=False)
    humor_level: Mapped[float] = mapped_column(Float, nullable=False)
    attachment_level: Mapped[float] = mapped_column(Float, nullable=False)
    
    # Timestamp
    snapshot_date: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
        index=True
    )
    
    # Relationships
    agent: Mapped["Agent"] = relationship("Agent", back_populates="personality_snapshots")

    def __repr__(self) -> str:
        return f"<PersonalitySnapshot {self.id} agent={self.agent_id} date={self.snapshot_date}>"
