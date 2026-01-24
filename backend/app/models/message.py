"""Message database model."""
from datetime import datetime
from sqlalchemy import Integer, String, Text, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from app.db.session import Base


class MessageSender(str, enum.Enum):
    """Message sender type."""
    USER = "user"
    AI = "ai"


class Message(Base):
    """Message model for chat history."""
    
    __tablename__ = "messages"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    sender: Mapped[MessageSender] = mapped_column(SQLEnum(MessageSender), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Optional scene/context tag for future features
    scene_tag: Mapped[str] = mapped_column(String, nullable=True)

    # Nested Chat / Replies
    parent_id: Mapped[int] = mapped_column(Integer, ForeignKey("messages.id"), nullable=True, index=True)
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="messages")
    
    # Self-referential relationship for threading
    parent: Mapped["Message"] = relationship("Message", remote_side=[id], back_populates="replies")
    replies: Mapped[list["Message"]] = relationship("Message", back_populates="parent", cascade="all, delete-orphan")
    
    def __repr__(self) -> str:
        return f"<Message(id={self.id}, sender={self.sender}, parent_id={self.parent_id}, timestamp={self.timestamp})>"
