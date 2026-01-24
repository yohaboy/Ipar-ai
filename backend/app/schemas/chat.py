"""Chat message schemas."""
from datetime import datetime
from pydantic import BaseModel, Field
from typing import List, Optional


class MessageCreate(BaseModel):
    """Message creation request schema."""
    content: str = Field(..., min_length=1, max_length=2000)
    parent_id: Optional[int] = None


class MessageResponse(BaseModel):
    """Message response schema."""
    id: int
    sender: str
    content: str
    timestamp: datetime
    parent_id: Optional[int] = None
    
    model_config = {"from_attributes": True}


class ChatResponse(BaseModel):
    """Chat response with AI message."""
    user_message: MessageResponse
    ai_message: MessageResponse


class ChatHistoryResponse(BaseModel):
    """Chat history response with pagination."""
    messages: List[MessageResponse]
    total: int
    page: int
    page_size: int


class ThreadResponse(BaseModel):
    """Response for a specific message thread."""
    root_message: MessageResponse
    replies: List[MessageResponse]
    
    model_config = {"from_attributes": True}
