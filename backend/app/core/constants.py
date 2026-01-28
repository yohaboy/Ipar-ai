"""
Application constants.
Centralized location for all magic numbers and strings.
"""
from enum import Enum


# Pagination
class PaginationDefaults:
    """Default pagination values."""
    DEFAULT_LIMIT = 50
    MAX_LIMIT = 100
    DEFAULT_OFFSET = 0


# Message limits
class MessageLimits:
    """Message content limits."""
    MIN_LENGTH = 1
    MAX_LENGTH = 4000
    MAX_MENTIONS = 20


# Chat limits
class ChatLimits:
    """Chat configuration limits."""
    MIN_TITLE_LENGTH = 1
    MAX_TITLE_LENGTH = 200
    MAX_DESCRIPTION_LENGTH = 1000
    MAX_PARTICIPANTS = 100
    MIN_GROUP_PARTICIPANTS = 2


# WebSocket
class WebSocketConfig:
    """WebSocket configuration."""
    HEARTBEAT_INTERVAL = 30  # seconds
    MAX_CONNECTIONS_PER_USER = 5
    RECONNECT_TIMEOUT = 60  # seconds


# Cache TTL (in seconds)
class CacheTTL:
    """Cache time-to-live values."""
    PRESENCE = 3600  # 1 hour
    MESSAGES = 300  # 5 minutes
    USER_PROFILE = 1800  # 30 minutes
    CHAT_METADATA = 600  # 10 minutes


# Rate limiting
class RateLimits:
    """Rate limiting configuration."""
    REQUESTS_PER_MINUTE = 60
    MESSAGES_PER_MINUTE = 30
    LOGIN_ATTEMPTS_PER_MINUTE = 5


# Roles
class UserRole(str, Enum):
    """User roles in a chat."""
    ADMIN = "admin"
    MEMBER = "member"
    OWNER = "owner"


# Message types
class MessageType(str, Enum):
    """Types of messages."""
    TEXT = "text"
    IMAGE = "image"
    VIDEO = "video"
    FILE = "file"
    VOICE = "voice"
    SYSTEM = "system"


# Participant types
class ParticipantType(str, Enum):
    """Types of chat participants."""
    USER = "user"
    AGENT = "agent"


# Sender types
class SenderType(str, Enum):
    """Types of message senders."""
    USER = "user"
    AGENT = "agent"
    SYSTEM = "system"


# WebSocket actions
class WebSocketAction(str, Enum):
    """WebSocket client actions."""
    SUBSCRIBE = "subscribe"
    UNSUBSCRIBE = "unsubscribe"
    TYPING = "typing"
    MARK_READ = "mark_read"
    HEARTBEAT = "heartbeat"


# WebSocket event types
class WebSocketEventType(str, Enum):
    """WebSocket server event types."""
    CONNECTED = "connected"
    SUBSCRIBED = "subscribed"
    MESSAGE = "message"
    OFFLINE_MESSAGE = "offline_message"
    TYPING = "typing"
    PRESENCE = "presence"
    RECEIPT = "receipt"
    ERROR = "error"
    PONG = "pong"


# Receipt status
class ReceiptStatus(str, Enum):
    """Message receipt status."""
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"


# Redis key prefixes
class RedisKeys:
    """Redis key prefixes."""
    PRESENCE_AGENT = "presence:agent:{agent_id}"
    PRESENCE_USER = "presence:user:{user_id}"
    MESSAGES_CHAT = "messages:chat:{chat_id}:recent"
    WS_CONNECTIONS_USER = "ws:connections:user:{user_id}"
    WS_INSTANCE = "ws:instance:{instance_id}:connections"
    RATE_LIMIT_USER = "rate_limit:user:{user_id}:{endpoint}"


# Redis channels
class RedisChannels:
    """Redis pub/sub channels."""
    CHAT = "chat:{chat_id}"
    PRESENCE = "presence"
    TYPING = "typing:{chat_id}"
    RECEIPTS = "receipts:{chat_id}"


# AI Agent
class AIAgentConfig:
    """AI agent configuration."""
    RESPONSE_TIMEOUT = 30  # seconds
    MAX_RETRIES = 3
    MAX_CONTEXT_MESSAGES = 50
    MENTION_RESPONSE_PROBABILITY = 1.0  # Always respond to mentions
    REPLY_RESPONSE_PROBABILITY = 1.0  # Always respond to replies
    GENERAL_RESPONSE_PROBABILITY = 0.15  # 15% chance for general messages


# Offline messages
class OfflineMessageConfig:
    """Offline message configuration."""
    RETENTION_DAYS = 30
    MAX_QUEUE_SIZE_PER_USER = 1000
    PRIORITY_MENTION = 10
    PRIORITY_REPLY = 8
    PRIORITY_NORMAL = 5


# Database
class DatabaseConfig:
    """Database configuration."""
    MIN_POOL_SIZE = 5
    MAX_POOL_SIZE = 20
    POOL_OVERFLOW = 10
    POOL_TIMEOUT = 30  # seconds
    POOL_RECYCLE = 3600  # 1 hour


# Logging
class LogLevel(str, Enum):
    """Logging levels."""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


# HTTP status messages
class StatusMessages:
    """Standard HTTP status messages."""
    CREATED = "Resource created successfully"
    UPDATED = "Resource updated successfully"
    DELETED = "Resource deleted successfully"
    NOT_FOUND = "Resource not found"
    UNAUTHORIZED = "Authentication required"
    FORBIDDEN = "Permission denied"
    VALIDATION_ERROR = "Validation error"
    INTERNAL_ERROR = "Internal server error"
