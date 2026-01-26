"""ChatParticipant model - links users and agents to chats."""
from sqlalchemy import Column, Integer, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime

from app.db.base_class import Base


class ChatParticipant(Base):
    """
    Represent participants in a chat room.
    In this simplified system:
    - User is the owner of the chat (always present)
    - Agents are the other participants
    """
    __tablename__ = "chat_participants"

    id = Column(Integer, primary_key=True, index=True)
    chat_id = Column(Integer, ForeignKey("chats.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Which agent is this participant?
    agent_id = Column(Integer, ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True)
    
    joined_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    chat = relationship("Chat", back_populates="participants")
    agent = relationship("Agent", back_populates="chat_participants")

    def __repr__(self):
        return f"<ChatParticipant chat_id={self.chat_id} agent_id={self.agent_id}>"
