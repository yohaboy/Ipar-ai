"""User database model."""
from datetime import datetime
from sqlalchemy import Integer, String, DateTime, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.core.config import settings


class User(Base):
    """User model with age validation and authentication."""
    
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String, unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String, nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    last_seen: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    ai_profile: Mapped["AIProfile"] = relationship("AIProfile", back_populates="user", uselist=False)
    user_memory: Mapped["UserMemory"] = relationship("UserMemory", back_populates="user", uselist=False)
    messages: Mapped[list["Message"]] = relationship("Message", back_populates="user")
    chat_participations: Mapped[list["ChatParticipant"]] = relationship("ChatParticipant", back_populates="user")
    
    # Age constraint (18+)
    __table_args__ = (
        CheckConstraint(f"age >= {settings.MINIMUM_USER_AGE}", name="user_age_minimum"),
    )
    
    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email}, age={self.age})>"
