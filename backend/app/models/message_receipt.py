"""Message receipt model for delivery and read tracking."""
from sqlalchemy import Column, BigInteger, Integer, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from datetime import datetime

from app.db.base_class import Base


class MessageReceipt(Base):
    """
    Tracks message delivery and read status for each participant.
    Enables Telegram-like double-check (delivered) and blue-check (read) indicators.
    """
    __tablename__ = "message_receipts"

    id = Column(BigInteger, primary_key=True, index=True)
    message_id = Column(BigInteger, ForeignKey("chat_messages.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Participant who received the message (user or agent)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    agent_id = Column(Integer, ForeignKey("agents.id", ondelete="CASCADE"), nullable=True)
    
    # Delivery and read timestamps
    delivered_at = Column(DateTime, nullable=True)  # When message was delivered to client
    read_at = Column(DateTime, nullable=True)  # When user/agent read the message
    
    # Relationships
    message = relationship("ChatMessage", back_populates="receipts")
    user = relationship("User")
    agent = relationship("Agent")
    
    # Ensure one receipt per participant per message
    __table_args__ = (
        UniqueConstraint('message_id', 'user_id', 'agent_id', name='uq_receipt_participant'),
    )
    
    def __repr__(self):
        participant = f"user:{self.user_id}" if self.user_id else f"agent:{self.agent_id}"
        return f"<MessageReceipt msg={self.message_id} {participant} delivered={bool(self.delivered_at)} read={bool(self.read_at)}>"
    
    @property
    def is_delivered(self) -> bool:
        """Check if message was delivered."""
        return self.delivered_at is not None
    
    @property
    def is_read(self) -> bool:
        """Check if message was read."""
        return self.read_at is not None
    
    def mark_delivered(self):
        """Mark message as delivered."""
        if not self.delivered_at:
            self.delivered_at = datetime.utcnow()
    
    def mark_read(self):
        """Mark message as read (also marks as delivered)."""
        now = datetime.utcnow()
        if not self.delivered_at:
            self.delivered_at = now
        if not self.read_at:
            self.read_at = now
