"""Agent database model - represents AI personalities."""
from datetime import datetime
from typing import TYPE_CHECKING
from sqlalchemy import Integer, String, Float, Boolean, DateTime, Text, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from app.db.base_class import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.chat import Chat
    from app.models.chat_message import ChatMessage
    from app.models.chat_participant import ChatParticipant
    from app.models.memory import LongTermMemory, EpisodicMemory, PersonalitySnapshot


class AgentCategory(str, enum.Enum):
    """Agent category types."""
    ROMANTIC = "romantic"
    FRIEND = "friend"
    SUPPORTER = "supporter"


class GroupPersonalityType(str, enum.Enum):
    """Group agent personality types."""
    LEADER = "leader"
    EMOTIONAL = "emotional"
    LOGICAL = "logical"
    PLAYFUL = "playful"


class Agent(Base):
    """
    AI Agent - represents a distinct AI personality.
    Can be a personal agent (1:1 with user) or a group agent.
    """
    __tablename__ = "agents"

    # Primary fields
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    gender: Mapped[str] = mapped_column(String(20), nullable=False)  # "male", "female"
    age: Mapped[int] = mapped_column(Integer, nullable=False, default=25)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Agent type
    is_personal_agent: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_group_agent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # For personal agents
    owner_user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )
    category: Mapped[AgentCategory | None] = mapped_column(
        SQLEnum(AgentCategory),
        nullable=True
    )
    
    # For group agents
    group_personality_type: Mapped[GroupPersonalityType | None] = mapped_column(
        SQLEnum(GroupPersonalityType),
        nullable=True
    )
    
    # Personality traits (0.0 to 1.0)
    affection_level: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    playfulness: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    emotional_sensitivity: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    humor_level: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    attachment_level: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    
    # Additional personality attributes
    personality_archetype: Mapped[str] = mapped_column(String(50), default="balanced", nullable=False)
    humor_style: Mapped[str] = mapped_column(String(50), default="playful", nullable=False)
    communication_pace: Mapped[str] = mapped_column(String(50), default="moderate", nullable=False)
    
    # System prompt (generated from onboarding or preset for group agents)
    base_system_prompt: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Presence tracking
    is_online: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_seen: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    entered_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )
    
    # Relationships
    owner_user: Mapped["User | None"] = relationship(
        "User",
        back_populates="personal_agent",
        foreign_keys=[owner_user_id]
    )
    chat_participants: Mapped[list["ChatParticipant"]] = relationship(
        "ChatParticipant",
        back_populates="agent",
        cascade="all, delete-orphan"
    )
    messages: Mapped[list["ChatMessage"]] = relationship(
        "ChatMessage",
        back_populates="sender_agent",
        foreign_keys="ChatMessage.sender_agent_id",
        cascade="all, delete-orphan"
    )
    long_term_memories: Mapped[list["LongTermMemory"]] = relationship(
        "LongTermMemory",
        back_populates="agent",
        cascade="all, delete-orphan"
    )
    episodic_memories: Mapped[list["EpisodicMemory"]] = relationship(
        "EpisodicMemory",
        back_populates="agent",
        cascade="all, delete-orphan"
    )
    personality_snapshots: Mapped[list["PersonalitySnapshot"]] = relationship(
        "PersonalitySnapshot",
        back_populates="agent",
        cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        agent_type = "personal" if self.is_personal_agent else "group"
        return f"<Agent {self.name} ({self.gender}, {agent_type})>"
    
    def to_dict(self) -> dict:
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "name": self.name,
            "gender": self.gender,
            "age": self.age,
            "description": self.description,
            "is_personal_agent": self.is_personal_agent,
            "is_group_agent": self.is_group_agent,
            "category": self.category.value if self.category else None,
            "group_personality_type": self.group_personality_type.value if self.group_personality_type else None,
            "personality_archetype": self.personality_archetype,
            "is_online": self.is_online,
            "last_seen": self.last_seen.isoformat() if self.last_seen else None,
            "traits": {
                "affection_level": self.affection_level,
                "playfulness": self.playfulness,
                "emotional_sensitivity": self.emotional_sensitivity,
                "humor_level": self.humor_level,
                "attachment_level": self.attachment_level,
            },
            "humor_style": self.humor_style,
            "communication_pace": self.communication_pace,
        }
