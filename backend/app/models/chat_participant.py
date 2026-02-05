"""Chat participant model - links agents to chats."""
from datetime import datetime
from typing import TYPE_CHECKING
from sqlalchemy import Integer, DateTime, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base_class import Base

if TYPE_CHECKING:
    from app.models.chat import Chat
    from app.models.agent import Agent


class ChatParticipant(Base):
    """
    Represents an agent's participation in a chat.
    Links agents to chats (especially for group chats).
    """
    __tablename__ = "chat_participants"

    # Primary fields
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    chat_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("chats.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    agent_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Participant state
    last_read_message_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    
    # Per-agent Medium-Term Context
    context_state: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    
    # Timestamps
    joined_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    chat: Mapped["Chat"] = relationship("Chat", back_populates="participants")
    agent: Mapped["Agent"] = relationship("Agent", back_populates="chat_participants")

    def __repr__(self) -> str:
        return f"<ChatParticipant agent={self.agent_id} in chat={self.chat_id}>"
