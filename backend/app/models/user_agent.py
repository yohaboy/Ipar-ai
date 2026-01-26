"""UserAgent model - tracks which agents a user has added."""
from sqlalchemy import Column, Integer, ForeignKey, Boolean, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime

from app.db.base_class import Base


class UserAgent(Base):
    """
    Represents a user's collection of agents.
    Tracks which agents the user has added and which is their primary.
    """
    __tablename__ = "user_agents"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    agent_id = Column(Integer, ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Is this the user's primary/first agent (chosen at registration)?
    is_primary = Column(Boolean, default=False)
    
    # When was this agent added to user's collection
    added_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="user_agents")
    agent = relationship("Agent", back_populates="user_agents")

    def __repr__(self):
        return f"<UserAgent user_id={self.user_id} agent_id={self.agent_id} primary={self.is_primary}>"
