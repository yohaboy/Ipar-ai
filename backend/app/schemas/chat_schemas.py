"""Pydantic schemas for chat-related models."""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict


# ============= Agent Schemas =============

class AgentBase(BaseModel):
    """Base agent schema."""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    personality_archetype: str = Field(default="balanced", max_length=50)
    humor_style: str = Field(default="playful", max_length=50)
    affection_level: float = Field(default=0.5, ge=0.0, le=1.0)
    playfulness: float = Field(default=0.5, ge=0.0, le=1.0)
    emotional_sensitivity: float = Field(default=0.5, ge=0.0, le=1.0)
    system_prompt: Optional[str] = None


class AgentCreate(AgentBase):
    """Schema for creating an agent."""
    pass


class AgentUpdate(BaseModel):
    """Schema for updating an agent."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    personality_archetype: Optional[str] = Field(None, max_length=50)
    humor_style: Optional[str] = Field(None, max_length=50)
    affection_level: Optional[float] = Field(None, ge=0.0, le=1.0)
    playfulness: Optional[float] = Field(None, ge=0.0, le=1.0)
    emotional_sensitivity: Optional[float] = Field(None, ge=0.0, le=1.0)
    system_prompt: Optional[str] = None


class AgentResponse(AgentBase):
    """Schema for agent response."""
    id: int
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ============= Agent Clone Schemas =============

class AgentCloneBase(BaseModel):
    """Base agent clone schema."""
    clone_name: str = Field(..., min_length=1, max_length=100)
    clone_description: Optional[str] = None
    personality_variation: Optional[str] = Field(None, max_length=200)
    affection_modifier: float = Field(default=0.0, ge=-0.3, le=0.3)
    playfulness_modifier: float = Field(default=0.0, ge=-0.3, le=0.3)
    auto_respond_when_offline: bool = False
    offline_message: Optional[str] = None


class AgentCloneCreate(AgentCloneBase):
    """Schema for creating an agent clone."""
    pass


class AgentCloneUpdate(BaseModel):
    """Schema for updating an agent clone."""
    clone_name: Optional[str] = Field(None, min_length=1, max_length=100)
    clone_description: Optional[str] = None
    personality_variation: Optional[str] = Field(None, max_length=200)
    affection_modifier: Optional[float] = Field(None, ge=-0.3, le=0.3)
    playfulness_modifier: Optional[float] = Field(None, ge=-0.3, le=0.3)
    auto_respond_when_offline: Optional[bool] = None
    offline_message: Optional[str] = None


class PresenceUpdate(BaseModel):
    """Schema for updating presence status."""
    is_online: bool


class AgentCloneResponse(AgentCloneBase):
    """Schema for agent clone response."""
    id: int
    base_agent_id: int
    is_online: bool
    last_seen: datetime
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class AgentCloneWithAgent(AgentCloneResponse):
    """Agent clone response with base agent info."""
    base_agent: AgentResponse
    
    model_config = ConfigDict(from_attributes=True)


# ============= Chat Schemas =============

class ChatCreate(BaseModel):
    """Schema for creating a chat."""
    chat_type: str = Field(default="direct", pattern="^(direct|group)$")
    title: Optional[str] = Field(None, max_length=200)
    participant_user_ids: Optional[List[int]] = Field(default_factory=list)
    participant_clone_ids: Optional[List[int]] = Field(default_factory=list)


class ChatResponse(BaseModel):
    """Schema for chat response."""
    id: int
    chat_type: str
    title: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime
    last_message_at: datetime
    participant_count: int = 0
    
    model_config = ConfigDict(from_attributes=True)


class ChatDetailResponse(ChatResponse):
    """Detailed chat response with participants."""
    participants: List["ChatParticipantResponse"]
    
    model_config = ConfigDict(from_attributes=True)


# ============= Chat Participant Schemas =============

class ChatParticipantResponse(BaseModel):
    """Schema for chat participant response."""
    id: int
    chat_id: int
    participant_type: str
    user_id: Optional[int]
    agent_clone_id: Optional[int]
    display_name: Optional[str]
    joined_at: datetime
    is_active: bool
    
    # Presence info (for AI clones)
    is_online: Optional[bool] = None
    last_seen: Optional[datetime] = None
    
    model_config = ConfigDict(from_attributes=True)


# ============= Chat Message Schemas =============

class ChatMessageCreate(BaseModel):
    """Schema for creating a chat message."""
    content: str = Field(..., min_length=1)
    parent_message_id: Optional[int] = None


class ChatMessageResponse(BaseModel):
    """Schema for chat message response."""
    id: int
    chat_id: int
    sender_participant_id: int
    content: str
    timestamp: datetime
    is_edited: bool
    edited_at: Optional[datetime]
    parent_message_id: Optional[int]
    is_delivered: bool
    
    # Sender info
    sender_type: Optional[str] = None
    sender_name: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)


class ChatMessageListResponse(BaseModel):
    """Schema for paginated message list."""
    messages: List[ChatMessageResponse]
    total: int
    page: int
    page_size: int
    has_more: bool


# ============= WebSocket Schemas =============

class WebSocketMessage(BaseModel):
    """Schema for WebSocket messages."""
    type: str  # "message", "presence", "typing", "error"
    data: dict


class TypingIndicator(BaseModel):
    """Schema for typing indicator."""
    chat_id: int
    participant_id: int
    is_typing: bool


class PresenceNotification(BaseModel):
    """Schema for presence notifications."""
    clone_id: int
    is_online: bool
    last_seen: datetime


# Rebuild models to resolve forward references
ChatDetailResponse.model_rebuild()
