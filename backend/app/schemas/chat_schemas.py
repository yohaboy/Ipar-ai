"""Simplified Pydantic schemas for the chat system."""
from datetime import datetime
from typing import Optional, List, Dict
from pydantic import BaseModel, Field, ConfigDict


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
    title: Optional[str]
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
    is_read: bool
    message_group_id: Optional[str] = None
    sequence_number: Optional[int] = None
    
    model_config = ConfigDict(from_attributes=True)


class ChatMessageListResponse(BaseModel):
    """Paginated message list."""
    messages: List[ChatMessageResponse]
    total: int
    has_more: bool
    
    model_config = ConfigDict(from_attributes=True)
