"""Chat message model."""
from datetime import datetime
from typing import TYPE_CHECKING
from sqlalchemy import Integer, String, Boolean, DateTime, ForeignKey, Text, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from app.db.base_class import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.agent import Agent
    from app.models.chat import Chat
    from app.models.message_receipt import MessageReceipt


class MessageType(str, enum.Enum):
    """Message types."""
    TEXT = "text"
    SYSTEM = "system"


class ChatMessage(Base):
    """
    Represents a message in a chat.
    Can be sent by a user or an agent.
    """
    __tablename__ = "chat_messages"

    # Primary fields
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    chat_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("chats.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Sender (either user or agent, not both)
    sender_user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )
    sender_agent_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )
    
    # Content
    content: Mapped[str] = mapped_column(Text, nullable=False)
    message_type: Mapped[MessageType] = mapped_column(
        SQLEnum(MessageType),
        nullable=False,
        default=MessageType.TEXT
    )
    
    # Multi-message support (for splitting long responses)
    message_group_id: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    sequence_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    
    # Metadata
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
        index=True
    )
    
    # Relationships
    chat: Mapped["Chat"] = relationship("Chat", back_populates="messages")
    sender_user: Mapped["User | None"] = relationship(
        "User",
        back_populates="messages",
        foreign_keys=[sender_user_id]
    )
    sender_agent: Mapped["Agent | None"] = relationship(
        "Agent",
        back_populates="messages",
        foreign_keys=[sender_agent_id]
    )
    receipts: Mapped[list["MessageReceipt"]] = relationship(
        "MessageReceipt",
        back_populates="message",
        cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        sender = f"user_{self.sender_user_id}" if self.sender_user_id else f"agent_{self.sender_agent_id}"
        return f"<ChatMessage {self.id} from {sender} in chat {self.chat_id}>"
    
    def to_dict(self) -> dict:
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "chat_id": self.chat_id,
            "sender_user_id": self.sender_user_id,
            "sender_agent_id": self.sender_agent_id,
            "content": self.content,
            "message_type": self.message_type.value,
            "message_group_id": self.message_group_id,
            "sequence_number": self.sequence_number,
            "is_read": self.is_read,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
