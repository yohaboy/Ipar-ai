"""
Custom exceptions for the application.
Provides clear, typed exceptions for better error handling.
"""
from typing import Any, Optional
from fastapi import HTTPException, status


class AppException(Exception):
    """Base exception for all application exceptions."""
    
    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        details: Optional[dict[str, Any]] = None
    ):
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


class NotFoundException(AppException):
    """Raised when a resource is not found."""
    
    def __init__(self, resource: str, identifier: Any):
        super().__init__(
            message=f"{resource} with id {identifier} not found",
            status_code=status.HTTP_404_NOT_FOUND,
            details={"resource": resource, "identifier": identifier}
        )


class UnauthorizedException(AppException):
    """Raised when user is not authenticated."""
    
    def __init__(self, message: str = "Not authenticated"):
        super().__init__(
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED
        )


class ForbiddenException(AppException):
    """Raised when user doesn't have permission."""
    
    def __init__(self, message: str = "Permission denied"):
        super().__init__(
            message=message,
            status_code=status.HTTP_403_FORBIDDEN
        )


class ValidationException(AppException):
    """Raised when validation fails."""
    
    def __init__(self, message: str, field: Optional[str] = None):
        details = {"field": field} if field else {}
        super().__init__(
            message=message,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            details=details
        )


class ConflictException(AppException):
    """Raised when there's a conflict (e.g., duplicate resource)."""
    
    def __init__(self, message: str):
        super().__init__(
            message=message,
            status_code=status.HTTP_409_CONFLICT
        )


class ServiceUnavailableException(AppException):
    """Raised when external service is unavailable."""
    
    def __init__(self, service: str, message: Optional[str] = None):
        super().__init__(
            message=message or f"{service} is currently unavailable",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            details={"service": service}
        )


class RateLimitException(AppException):
    """Raised when rate limit is exceeded."""
    
    def __init__(self, retry_after: Optional[int] = None):
        super().__init__(
            message="Rate limit exceeded. Please try again later.",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            details={"retry_after": retry_after} if retry_after else {}
        )


# Specific domain exceptions

class ChatNotFoundException(NotFoundException):
    """Raised when chat is not found."""
    
    def __init__(self, chat_id: int):
        super().__init__("Chat", chat_id)


class MessageNotFoundException(NotFoundException):
    """Raised when message is not found."""
    
    def __init__(self, message_id: int):
        super().__init__("Message", message_id)


class AgentNotFoundException(NotFoundException):
    """Raised when agent is not found."""
    
    def __init__(self, agent_id: int):
        super().__init__("Agent", agent_id)


class UserNotFoundException(NotFoundException):
    """Raised when user is not found."""
    
    def __init__(self, user_id: int):
        super().__init__("User", user_id)


class NotChatMemberException(ForbiddenException):
    """Raised when user is not a member of the chat."""
    
    def __init__(self, chat_id: int):
        super().__init__(f"You are not a member of chat {chat_id}")


class InsufficientPermissionsException(ForbiddenException):
    """Raised when user doesn't have required permissions."""
    
    def __init__(self, action: str):
        super().__init__(f"Insufficient permissions to {action}")


class InvalidCredentialsException(UnauthorizedException):
    """Raised when login credentials are invalid."""
    
    def __init__(self):
        super().__init__("Invalid username or password")


class AgentNotOwnedException(ForbiddenException):
    """Raised when user tries to access an agent they don't own."""
    
    def __init__(self, agent_id: int):
        super().__init__(f"Agent {agent_id} is not in your collection")
