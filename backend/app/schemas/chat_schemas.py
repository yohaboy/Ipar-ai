"""Simplified Pydantic schemas for the chat system."""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict


# ============= Agent Schemas =============

class AgentBase(BaseModel):
    """Base agent schema."""
    name: str = Field(..., min_length=1, max_length=100)
    gender: str = "female"
    age: int = 25
    description: Optional[str] = None
    personality_archetype: str = "balanced"
    is_starter: bool = False
    is_online: bool = True
    last_seen: datetime


class AgentResponse(AgentBase):
    """Schema for agent response."""
    id: int
    
    model_config = ConfigDict(from_attributes=True)


# ============= Chat Schemas =============

class ChatResponse(BaseModel):
    """Basic chat list response."""
    id: int
    chat_type: str
    title: Optional[str]
    is_active: bool
    last_message_at: datetime
    participant_count: int = 0
    
    model_config = ConfigDict(from_attributes=True)


class ChatParticipantResponse(BaseModel):
    """Simplified participant response."""
    id: int
    chat_id: int
    agent_id: int
    agent_name: str
    agent_gender: str
    is_online: bool
    last_seen: datetime
    
    model_config = ConfigDict(from_attributes=True)


class ChatDetailResponse(ChatResponse):
    """Detailed chat response with full participant info."""
    participants: List[ChatParticipantResponse]
    
    model_config = ConfigDict(from_attributes=True)


class GroupChatCreate(BaseModel):
    """Request to create a group chat."""
    agent_ids: List[int]
    title: str = Field(..., min_length=1, max_length=100)


# ============= Message Schemas =============

class ChatMessageCreate(BaseModel):
    """Request to send a message."""
    content: str = Field(..., min_length=1)
    reply_to_id: Optional[int] = None


class ChatMessageResponse(BaseModel):
    """Response for a message."""
    id: int
    chat_id: int
    sender_type: str  # "user" or "agent"
    sender_name: str
    sender_agent_id: Optional[int] = None
    content: str
    timestamp: datetime
    is_read: bool
    reply_to_id: Optional[int] = None
    replied_to_content: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)


class ChatMessageListResponse(BaseModel):
    """Paginated message list."""
    messages: List[ChatMessageResponse]
    total: int
    has_more: bool
    
    model_config = ConfigDict(from_attributes=True)


# ============= Registration Schemas =============

class UserRegisterWithAgent(BaseModel):
    """Registration request with starter agent selection."""
    email: str
    password: str
    age: int = Field(..., ge=18)
    selected_agent_id: int
