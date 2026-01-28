"""ChatMessage model - represents individual messages."""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime

from app.db.base_class import Base


class ChatMessage(Base):
    """
    Individual chat messages.
    Sender can be the user or an agent.
    """
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    chat_id = Column(Integer, ForeignKey("chats.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Message metadata
    sender_type = Column(String(20), nullable=False)  # "user" or "agent"
    sender_agent_id = Column(Integer, ForeignKey("agents.id"), nullable=True)  # Null if sent by user
    
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Optional features
    is_read = Column(Boolean, default=False)
    
    # Threading support
    reply_to_id = Column(Integer, ForeignKey("chat_messages.id", ondelete="SET NULL"), nullable=True)
    
    # Relationships
    chat = relationship("Chat", back_populates="messages")
    sender_agent = relationship("Agent", back_populates="messages")
    replied_to = relationship("ChatMessage", remote_side=[id], backref="replies")
    receipts = relationship("MessageReceipt", back_populates="message", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<ChatMessage id={self.id} chat_id={self.chat_id} sender={self.sender_type}>"
