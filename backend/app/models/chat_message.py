"""Chat message model - represents messages in chat rooms."""
from datetime import datetime
from sqlalchemy import Integer, String, Text, ForeignKey, DateTime, Boolean, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import TYPE_CHECKING, Optional

from app.db.session import Base

if TYPE_CHECKING:
    from app.models.chat import Chat
    from app.models.chat_participant import ChatParticipant


class ChatMessage(Base):
    """
    Chat message model.
    Represents individual messages in chat rooms.
    Optimized for efficient pagination and retrieval.
    """
    
    __tablename__ = "chat_messages"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    chat_id: Mapped[int] = mapped_column(Integer, ForeignKey("chats.id"), nullable=False, index=True)
    sender_participant_id: Mapped[int] = mapped_column(Integer, ForeignKey("chat_participants.id"), nullable=False, index=True)
    
    # Message content
    content: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Message metadata
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    is_edited: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    edited_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Threading support (replies to messages)
    parent_message_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("chat_messages.id"), nullable=True, index=True)
    
    # Delivery status (for future features)
    is_delivered: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    
    # Relationships
    chat: Mapped["Chat"] = relationship("Chat", back_populates="messages")
    sender: Mapped["ChatParticipant"] = relationship("ChatParticipant", foreign_keys=[sender_participant_id])
    
    # Self-referential for threading
    parent: Mapped[Optional["ChatMessage"]] = relationship("ChatMessage", remote_side=[id], back_populates="replies", foreign_keys=[parent_message_id])
    replies: Mapped[list["ChatMessage"]] = relationship("ChatMessage", back_populates="parent", cascade="all, delete-orphan", foreign_keys=[parent_message_id])
    
    # Composite indexes for efficient queries
    __table_args__ = (
        Index("idx_chat_timestamp", "chat_id", "timestamp"),  # For paginated message fetching
        Index("idx_chat_sender", "chat_id", "sender_participant_id"),  # For filtering by sender
    )
    
    def __repr__(self) -> str:
        return f"<ChatMessage(id={self.id}, chat_id={self.chat_id}, timestamp={self.timestamp})>"
