"""Chat room model - represents individual chat conversations."""
from datetime import datetime
from sqlalchemy import Integer, String, DateTime, Boolean, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum
from typing import TYPE_CHECKING

from app.db.session import Base

if TYPE_CHECKING:
    from app.models.chat_participant import ChatParticipant
    from app.models.chat_message import ChatMessage


class ChatType(str, enum.Enum):
    """Chat type enumeration."""
    DIRECT = "direct"  # 1-on-1 chat
    GROUP = "group"    # Group chat with multiple participants


class Chat(Base):
    """
    Chat room model.
    Represents a conversation space that can contain multiple participants.
    Similar to Telegram/WhatsApp chat rooms.
    """
    
    __tablename__ = "chats"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    
    # Chat metadata
    chat_type: Mapped[ChatType] = mapped_column(SQLEnum(ChatType), nullable=False, default=ChatType.DIRECT)
    title: Mapped[str] = mapped_column(String(200), nullable=True)  # For group chats
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    last_message_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Relationships
    participants: Mapped[list["ChatParticipant"]] = relationship("ChatParticipant", back_populates="chat", cascade="all, delete-orphan")
    messages: Mapped[list["ChatMessage"]] = relationship("ChatMessage", back_populates="chat", cascade="all, delete-orphan")
    
    def __repr__(self) -> str:
        return f"<Chat(id={self.id}, type={self.chat_type}, title={self.title})>"
