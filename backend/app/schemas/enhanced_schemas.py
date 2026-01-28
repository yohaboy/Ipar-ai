"""Enhanced schemas for Telegram-like features."""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class MessageStatus(str, Enum):
    """Message delivery status."""
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"


class ReceiptStatus(BaseModel):
    """Message receipt status for a participant."""
    participant_id: int
    participant_type: str  # "user" or "agent"
    participant_name: str
    delivered_at: Optional[datetime] = None
    read_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class MessageReceiptResponse(BaseModel):
    """Detailed receipt information for a message."""
    message_id: int
    total_recipients: int
    delivered_count: int
    read_count: int
    receipts: List[ReceiptStatus]
    
    class Config:
        from_attributes = True


class EnhancedChatMessageResponse(BaseModel):
    """Enhanced message response with receipt information."""
    id: int
    chat_id: int
    sender_type: str
    sender_name: str
    sender_agent_id: Optional[int] = None
    sender_user_id: Optional[int] = None
    content: str
    timestamp: datetime
    edited_at: Optional[datetime] = None
    is_deleted: bool = False
    
    # Threading
    reply_to_id: Optional[int] = None
    replied_to_content: Optional[str] = None
    reply_count: int = 0
    
    # Receipts
    delivery_status: MessageStatus = MessageStatus.SENT
    delivered_count: int = 0
    read_count: int = 0
    
    # Mentions
    mentions: List[str] = Field(default_factory=list)
    
    class Config:
        from_attributes = True


class MessageThreadResponse(BaseModel):
    """Thread of messages (parent + replies)."""
    parent_message: EnhancedChatMessageResponse
    replies: List[EnhancedChatMessageResponse]
    total_replies: int
    
    class Config:
        from_attributes = True


class TypingIndicator(BaseModel):
    """Typing indicator event."""
    chat_id: int
    user_id: Optional[int] = None
    agent_id: Optional[int] = None
    sender_name: str
    is_typing: bool


class PresenceUpdate(BaseModel):
    """Presence update event."""
    participant_type: str  # "user" or "agent"
    participant_id: int
    participant_name: str
    is_online: bool
    last_seen: datetime


class OnlineParticipant(BaseModel):
    """Online participant information."""
    id: int
    type: str  # "user" or "agent"
    name: str
    is_online: bool
    last_seen: datetime


class ChatParticipantDetail(BaseModel):
    """Detailed chat participant information."""
    id: int
    chat_id: int
    participant_type: str
    user_id: Optional[int] = None
    agent_id: Optional[int] = None
    name: str
    role: str = "member"  # "admin" or "member"
    is_online: bool = False
    last_seen: Optional[datetime] = None
    joined_at: datetime
    
    class Config:
        from_attributes = True


class EnhancedChatDetailResponse(BaseModel):
    """Enhanced chat details with online status."""
    id: int
    chat_type: str
    title: Optional[str] = None
    description: Optional[str] = None
    is_active: bool
    last_message_at: datetime
    participants: List[ChatParticipantDetail]
    online_count: int
    unread_count: int = 0
    
    class Config:
        from_attributes = True


class MessageMarkReadRequest(BaseModel):
    """Request to mark messages as read."""
    message_ids: List[int] = Field(..., min_items=1)


class MessageEditRequest(BaseModel):
    """Request to edit a message."""
    content: str = Field(..., min_length=1, max_length=4000)


class AddParticipantRequest(BaseModel):
    """Request to add participant to group chat."""
    participant_type: str = Field(..., pattern="^(user|agent)$")
    participant_id: int
    role: str = Field(default="member", pattern="^(admin|member)$")


class UpdateParticipantRoleRequest(BaseModel):
    """Request to update participant role."""
    role: str = Field(..., pattern="^(admin|member)$")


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


class AgentMentionContext(BaseModel):
    """Context for agent mentions in messages."""
    mentioned_agents: List[str]
    is_direct_mention: bool
    is_reply_to_agent: bool
    should_respond: bool
    response_priority: int  # 0-10, higher = more urgent


class ConversationContext(BaseModel):
    """Full conversation context for AI agents."""
    chat_id: int
    chat_type: str
    participants: List[str]
    online_participants: List[str]
    recent_messages: List[dict]
    current_message: dict
    mentions: List[str]
    reply_to: Optional[dict] = None
    agent_identity: dict
