"""
Chat-related Pydantic schemas.
Consolidated from multiple repetitive schema files.
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict
from enum import Enum


# ============= Shared Enums =============

class MessageStatus(str, Enum):
    """Message delivery status."""
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"


# ============= Agent Schemas =============

class AgentBase(BaseModel):
    """Base agent schema."""
    name: str = Field(..., min_length=1, max_length=100)
    gender: str
    age: int
    description: Optional[str] = None
    personality_archetype: str = "balanced"
    is_personal_agent: bool = True
    is_group_agent: bool = False
    is_online: bool = True
    last_seen: Optional[datetime] = None


class AgentResponse(AgentBase):
    """Schema for agent response."""
    id: int
    traits: Optional[Dict[str, float]] = None
    
    model_config = ConfigDict(from_attributes=True)


# ============= Chat Schemas =============

class ChatResponse(BaseModel):
    """Basic chat list response."""
    id: int
    chat_type: str
    title: Optional[str] = None
    is_active: bool
    last_message_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class ChatParticipantResponse(BaseModel):
    """Simplified participant response."""
    id: int
    chat_id: int
    agent_id: int
    agent_name: str
    agent_gender: str
    is_online: bool
    last_seen: Optional[datetime] = None
    
    model_config = ConfigDict(from_attributes=True)


class ChatDetailResponse(ChatResponse):
    """Detailed chat response with full participant info."""
    participants: List[ChatParticipantResponse]
    unread_count: int = 0
    
    model_config = ConfigDict(from_attributes=True)


class GroupChatCreate(BaseModel):
    """Request to create a group chat."""
    agent_ids: List[int]
    title: str = Field(..., min_length=1, max_length=100)


# ============= Message Schemas =============

class ChatMessageCreate(BaseModel):
    """Request to send a message."""
    content: str = Field(..., min_length=1)


class ChatMessageResponse(BaseModel):
    """Response for a message."""
    id: int
    chat_id: int
    sender_user_id: Optional[int] = None
    sender_agent_id: Optional[int] = None
    content: str
    created_at: datetime
    is_read: bool = False
    
    model_config = ConfigDict(from_attributes=True)


class ChatMessageListResponse(BaseModel):
    """Paginated message list."""
    messages: List[ChatMessageResponse]
    total: int
    has_more: bool
    
    model_config = ConfigDict(from_attributes=True)


# ============= WebSocket / Real-time Schemas =============

class WebSocketMessage(BaseModel):
    """WebSocket message format."""
    type: str  # "message", "typing", "presence", "receipt", "error"
    data: dict


class WebSocketAction(BaseModel):
    """WebSocket action from client."""
    action: str  # "subscribe", "unsubscribe", "typing", "mark_read", "heartbeat"
    chat_id: Optional[int] = None
    is_typing: Optional[bool] = None
    message_ids: Optional[List[int]] = None


class TypingIndicator(BaseModel):
    """Typing indicator event."""
    chat_id: int
    user_id: Optional[int] = None
    agent_id: Optional[int] = None
    sender_name: str
    is_typing: bool
