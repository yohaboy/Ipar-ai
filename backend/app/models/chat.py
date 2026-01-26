"""Chat model - represents conversations."""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from app.db.base_class import Base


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

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    chat_type = Column(SQLEnum(ChatType), nullable=False, default=ChatType.PERSONAL)
    title = Column(String(200), nullable=True)  # Optional, mainly for groups
    
    is_active = Column(Boolean, default=True)
    last_message_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="chats")
    participants = relationship("ChatParticipant", back_populates="chat", cascade="all, delete-orphan")
    messages = relationship("ChatMessage", back_populates="chat", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Chat {self.id} type={self.chat_type.value} user_id={self.user_id}>"
