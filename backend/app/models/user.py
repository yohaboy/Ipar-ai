"""User database model."""
from datetime import datetime
from typing import TYPE_CHECKING
from sqlalchemy import Integer, String, DateTime, CheckConstraint, Boolean, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.core.config import settings

if TYPE_CHECKING:
    from app.models.agent import Agent
    from app.models.chat import Chat
    from app.models.chat_message import ChatMessage
    from app.models.memory import LongTermMemory, EpisodicMemory


class User(Base):
    """User model with age validation, authentication, and onboarding."""
    
    __tablename__ = "users"
    
    # Primary fields
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String, unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String, nullable=False)
    
    # Profile
    gender: Mapped[str] = mapped_column(String(20), nullable=False)  # "male", "female", "other"
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    
    # Onboarding
    onboarding_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    onboarding_answers: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    
    # Presence & Geography
    timezone: Mapped[str] = mapped_column(String(50), default="UTC", nullable=False)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    last_seen: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    personal_agent: Mapped["Agent"] = relationship(
        "Agent",
        back_populates="owner_user",
        foreign_keys="Agent.owner_user_id",
        uselist=False,
        cascade="all, delete-orphan"
    )
    chats: Mapped[list["Chat"]] = relationship("Chat", back_populates="user", cascade="all, delete-orphan")
    messages: Mapped[list["ChatMessage"]] = relationship(
        "ChatMessage",
        back_populates="sender_user",
        foreign_keys="ChatMessage.sender_user_id",
        cascade="all, delete-orphan"
    )
    long_term_memories: Mapped[list["LongTermMemory"]] = relationship(
        "LongTermMemory",
        back_populates="user",
        cascade="all, delete-orphan"
    )
    episodic_memories: Mapped[list["EpisodicMemory"]] = relationship(
        "EpisodicMemory",
        back_populates="user",
        cascade="all, delete-orphan"
    )
    
    # Age constraint (18+)
    __table_args__ = (
        CheckConstraint(f"age >= {settings.MINIMUM_USER_AGE}", name="user_age_minimum"),
    )
    
    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email}, gender={self.gender}, age={self.age})>"
