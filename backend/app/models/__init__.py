"""Register all models for Alembic and global access."""
from app.db.base_class import Base
from app.models.user import User
from app.models.agent import Agent
from app.models.user_agent import UserAgent
from app.models.chat import Chat, ChatType
from app.models.chat_participant import ChatParticipant
from app.models.chat_message import ChatMessage
from app.models.message_receipt import MessageReceipt
from app.models.offline_queue import OfflineMessageQueue

__all__ = [
    "Base",
    "User",
    "Agent",
    "UserAgent",
    "Chat",
    "ChatType",
    "ChatParticipant",
    "ChatMessage",
    "MessageReceipt",
    "OfflineMessageQueue",
]

