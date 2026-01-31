"""Onboarding models - for multi-step user onboarding."""
from datetime import datetime
from typing import TYPE_CHECKING
from sqlalchemy import Integer, String, DateTime, ForeignKey, Text, JSON, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from app.db.base_class import Base

if TYPE_CHECKING:
    from app.models.user import User


class QuestionType(str, enum.Enum):
    """Types of onboarding questions."""
    MULTIPLE_CHOICE = "multiple_choice"
    SCALE = "scale"
    TEXT = "text"


class OnboardingQuestion(Base):
    """
    Onboarding questions for personality generation.
    """
    __tablename__ = "onboarding_questions"

    # Primary fields
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    step: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    
    # Question details
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    question_type: Mapped[QuestionType] = mapped_column(
        SQLEnum(QuestionType),
        nullable=False
    )
    
    # Options (for multiple choice)
    options: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    
    # What traits this question affects
    affects_traits: Mapped[list | None] = mapped_column(JSON, nullable=True)
    
    # Metadata
    is_active: Mapped[bool] = mapped_column(Integer, default=True, nullable=False)
    order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self) -> str:
        return f"<OnboardingQuestion {self.id} step={self.step}>"


class OnboardingAnswer(Base):
    """
    User answers to onboarding questions.
    """
    __tablename__ = "onboarding_answers"

    # Primary fields
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    question_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("onboarding_questions.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Answer (can be string, int, or float depending on question type)
    answer_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    answer_numeric: Mapped[float | None] = mapped_column(Integer, nullable=True)
    
    # Timestamp
    answered_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self) -> str:
        return f"<OnboardingAnswer {self.id} user={self.user_id} question={self.question_id}>"
