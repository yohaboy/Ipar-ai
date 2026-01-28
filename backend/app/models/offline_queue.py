"""Offline message queue for participants who are offline."""
from sqlalchemy import Column, BigInteger, Integer, String, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime

from app.db.base_class import Base


class OfflineMessageQueue(Base):
    """
    Queues messages for offline participants.
    When a participant comes online, they receive all queued messages.
    """
    __tablename__ = "offline_message_queue"

    id = Column(BigInteger, primary_key=True, index=True)
    
    # Participant type and ID
    participant_type = Column(String(20), nullable=False)  # "user" or "agent"
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    agent_id = Column(Integer, ForeignKey("agents.id", ondelete="CASCADE"), nullable=True, index=True)
    
    # Message reference
    message_id = Column(BigInteger, ForeignKey("chat_messages.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Queue metadata
    queued_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    delivered = Column(Boolean, default=False, nullable=False, index=True)
    delivered_at = Column(DateTime, nullable=True)
    
    # Priority (for future use: urgent messages, mentions, etc.)
    priority = Column(Integer, default=0)  # Higher = more important
    
    # Relationships
    message = relationship("ChatMessage")
    user = relationship("User")
    agent = relationship("Agent")
    
    def __repr__(self):
        participant = f"user:{self.user_id}" if self.user_id else f"agent:{self.agent_id}"
        return f"<OfflineQueue {participant} msg={self.message_id} delivered={self.delivered}>"
    
    def mark_delivered(self):
        """Mark message as delivered to the participant."""
        self.delivered = True
        self.delivered_at = datetime.utcnow()
