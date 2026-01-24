"""AI Profile database model."""
from sqlalchemy import Integer, String, Float, ForeignKey, CheckConstraint, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from app.db.session import Base
from app.core.config import settings


class AIGender(str, enum.Enum):
    """AI gender options."""
    MALE = "male"
    FEMALE = "female"


class AIProfile(Base):
    """AI profile model with personality traits and age validation."""
    
    __tablename__ = "ai_profiles"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    
    # Basic info
    gender: Mapped[AIGender] = mapped_column(SQLEnum(AIGender), nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    
    # Personality traits (0.0 to 1.0 scale)
    personality_archetype: Mapped[str] = mapped_column(String, nullable=False, default="balanced")
    humor_style: Mapped[str] = mapped_column(String, nullable=False, default="playful")
    affection_level: Mapped[float] = mapped_column(Float, nullable=False, default=0.3)
    playfulness: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    emotional_sensitivity: Mapped[float] = mapped_column(Float, nullable=False, default=0.6)
    
    # Relationship
    user: Mapped["User"] = relationship("User", back_populates="ai_profile")
    
    # Age constraint (18+)
    __table_args__ = (
        CheckConstraint(f"age >= {settings.MINIMUM_AI_AGE}", name="ai_age_minimum"),
        CheckConstraint("affection_level >= 0.0 AND affection_level <= 1.0", name="affection_level_range"),
        CheckConstraint("playfulness >= 0.0 AND playfulness <= 1.0", name="playfulness_range"),
        CheckConstraint("emotional_sensitivity >= 0.0 AND emotional_sensitivity <= 1.0", name="emotional_sensitivity_range"),
    )
    
    def __repr__(self) -> str:
        return f"<AIProfile(id={self.id}, name={self.name}, gender={self.gender}, age={self.age})>"
