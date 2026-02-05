"""Chat model - represents conversations."""
from datetime import datetime
from typing import TYPE_CHECKING
from sqlalchemy import Integer, String, Boolean, DateTime, ForeignKey, Enum as SQLEnum, ARRAY, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from app.db.base_class import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.chat_participant import ChatParticipant
    from app.models.chat_message import ChatMessage


class ChatType(str, enum.Enum):
    """Chat types."""
    PERSONAL = "personal"  # 1:1 with a single agent
    GROUP = "group"  # Multiple agents + user


class Chat(Base):
    """
    Represents a conversation.
    Can be personal (1:1 with agent) or group (multiple agents).
    """
    __tablename__ = "chats"

    # Primary fields
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Chat type
    chat_type: Mapped[ChatType] = mapped_column(
        SQLEnum(ChatType),
        nullable=False,
        default=ChatType.PERSONAL
    )
    
    # Metadata
    title: Mapped[str | None] = mapped_column(String(200), nullable=True)  # Optional, mainly for groups
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    
    # Timestamps
    last_message_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
        index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )
    
    # Context State (Medium-Term Context)
    context_state: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="chats")
    participants: Mapped[list["ChatParticipant"]] = relationship(
        "ChatParticipant",
        back_populates="chat",
        cascade="all, delete-orphan"
    )
    messages: Mapped[list["ChatMessage"]] = relationship(
        "ChatMessage",
        back_populates="chat",
        cascade="all, delete-orphan",
        order_by="ChatMessage.created_at"
    )

    def __repr__(self) -> str:
        return f"<Chat {self.id} type={self.chat_type.value} user_id={self.user_id}>"
    
    def to_dict(self) -> dict:
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "chat_type": self.chat_type.value,
            "title": self.title,
            "is_active": self.is_active,
            "last_message_at": self.last_message_at.isoformat() if self.last_message_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
