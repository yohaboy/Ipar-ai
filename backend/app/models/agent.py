"""Agent model - represents AI personalities."""
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text
from sqlalchemy.orm import relationship
from datetime import datetime

from app.db.base_class import Base


class Agent(Base):
    """
    AI Agent - represents a distinct AI personality.
    No clones - agents are used directly in chats.
    """
    __tablename__ = "agents"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, index=True)
    gender = Column(String(20), nullable=False, default="female")  # "male", "female"
    age = Column(Integer, nullable=False, default=25)
    description = Column(Text, nullable=True)
    
    # Personality traits
    personality_archetype = Column(String(50), default="balanced")
    humor_style = Column(String(50), default="playful")
    affection_level = Column(Float, default=0.5)  # 0.0 to 1.0
    playfulness = Column(Float, default=0.5)
    emotional_sensitivity = Column(Float, default=0.5)
    
    # System prompt for AI generation
    system_prompt = Column(Text, nullable=True)
    
    # Starter agent flag
    is_starter = Column(Boolean, default=False, index=True)
    
    # Presence tracking
    is_online = Column(Boolean, default=True)
    last_seen = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    user_agents = relationship("UserAgent", back_populates="agent", cascade="all, delete-orphan")
    chat_participants = relationship("ChatParticipant", back_populates="agent", cascade="all, delete-orphan")
    messages = relationship("ChatMessage", back_populates="sender_agent", foreign_keys="ChatMessage.sender_agent_id")

    def __repr__(self):
        return f"<Agent {self.name} ({self.gender})>"
    
    def to_dict(self):
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "name": self.name,
            "gender": self.gender,
            "age": self.age,
            "description": self.description,
            "personality_archetype": self.personality_archetype,
            "is_starter": self.is_starter,
            "is_online": self.is_online,
            "last_seen": self.last_seen.isoformat() if self.last_seen else None,
            "emotional_sensitivity": self.emotional_sensitivity,
            "affection_level": self.affection_level,
            "playfulness": self.playfulness,
            "humor_style": self.humor_style,
        }
