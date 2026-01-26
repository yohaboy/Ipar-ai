"""Chat participant model - links users and AI clones to chats."""
from datetime import datetime
from sqlalchemy import Integer, String, ForeignKey, DateTime, Boolean, Enum as SQLEnum, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum
from typing import TYPE_CHECKING, Optional

from app.db.session import Base

if TYPE_CHECKING:
    from app.models.chat import Chat
    from app.models.user import User
    from app.models.agent_clone import AgentClone


class ParticipantType(str, enum.Enum):
    """Participant type enumeration."""
    USER = "user"
    AI_CLONE = "ai_clone"


class ChatParticipant(Base):
    """
    Chat participant model.
    Links users and AI agent clones to chat rooms.
    A participant can be either a user or an AI clone.
    """
    
    __tablename__ = "chat_participants"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    chat_id: Mapped[int] = mapped_column(Integer, ForeignKey("chats.id"), nullable=False, index=True)
    
    # Participant identification (one of these will be set)
    participant_type: Mapped[ParticipantType] = mapped_column(SQLEnum(ParticipantType), nullable=False, index=True)
    user_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    agent_clone_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("agent_clones.id"), nullable=True, index=True)
    
    # Participant metadata
    joined_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    
    # Display name override (optional)
    display_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    # Relationships
    chat: Mapped["Chat"] = relationship("Chat", back_populates="participants")
    user: Mapped[Optional["User"]] = relationship("User", back_populates="chat_participations")
    agent_clone: Mapped[Optional["AgentClone"]] = relationship("AgentClone", back_populates="chat_participations")
    
    # Constraints: Ensure each participant is unique in a chat
    __table_args__ = (
        UniqueConstraint("chat_id", "user_id", name="unique_user_per_chat"),
        UniqueConstraint("chat_id", "agent_clone_id", name="unique_clone_per_chat"),
    )
    
    def __repr__(self) -> str:
        participant_id = self.user_id if self.participant_type == ParticipantType.USER else self.agent_clone_id
        return f"<ChatParticipant(chat_id={self.chat_id}, type={self.participant_type}, id={participant_id})>"
