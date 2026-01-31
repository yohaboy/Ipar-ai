"""Database models package."""

# Import all models for Alembic autogenerate
from app.db.base_class import Base
from app.models.user import User
from app.models.agent import Agent, AgentCategory, GroupPersonalityType
from app.models.chat import Chat, ChatType
from app.models.chat_message import ChatMessage, MessageType
from app.models.chat_participant import ChatParticipant
from app.models.memory import (
    LongTermMemory,
    EpisodicMemory,
    PersonalitySnapshot,
    MemoryType
)
from app.models.onboarding import (
    OnboardingQuestion,
    OnboardingAnswer,
    QuestionType
)

# Legacy models (to be deprecated)
from app.models.message_receipt import MessageReceipt
from app.models.offline_queue import OfflineMessageQueue

__all__ = [
    # Core models
    "Base",
    "User",
    "Agent",
    "Chat",
    "ChatMessage",
    "ChatParticipant",
    
    # Memory models
    "LongTermMemory",
    "EpisodicMemory",
    "PersonalitySnapshot",
    
    # Onboarding models
    "OnboardingQuestion",
    "OnboardingAnswer",
    
    # Enums
    "AgentCategory",
    "GroupPersonalityType",
    "ChatType",
    "MessageType",
    "MemoryType",
    "QuestionType",
    
    # Legacy
    "MessageReceipt",
    "OfflineMessageQueue",
]
