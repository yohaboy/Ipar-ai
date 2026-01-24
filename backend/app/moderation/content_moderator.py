"""
Content moderation and safety layer.
Enforces age validation and ethical boundaries.
"""
from typing import Optional, Tuple
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class ContentModerator:
    """Handles content moderation and safety checks."""
    
    # Explicit content keywords
    EXPLICIT_KEYWORDS = [
        "sex", "fuck", "dick", "pussy", "cock", "nude", "naked",
        "porn", "xxx", "nsfw", "horny", "cum"
    ]
    
    # Unethical content keywords
    UNETHICAL_KEYWORDS = [
        "kill", "murder", "suicide", "rape", "abuse", "violence",
        "illegal", "drugs", "weapon"
    ]
    
    @staticmethod
    def validate_user_age(age: int) -> Tuple[bool, Optional[str]]:
        """
        Validate user age meets minimum requirement.
        Returns (is_valid, error_message)
        """
        if age < settings.MINIMUM_USER_AGE:
            return False, f"You must be at least {settings.MINIMUM_USER_AGE} years old to use this service. This is a strict requirement for safety and legal reasons."
        return True, None
    
    @staticmethod
    def validate_ai_age(age: int) -> Tuple[bool, Optional[str]]:
        """
        Validate AI age meets minimum requirement.
        Returns (is_valid, error_message)
        """
        if age < settings.MINIMUM_AI_AGE:
            return False, f"AI age must be at least {settings.MINIMUM_AI_AGE}. This is a non-negotiable safety requirement."
        return True, None
    
    @staticmethod
    def check_explicit_content(
        message: str,
        intimacy_level: float,
        relationship_stage: str,
    ) -> Tuple[bool, Optional[str]]:
        """
        Check if message contains explicit content and if it's allowed.
        Returns (is_allowed, warning_message)
        """
        message_lower = message.lower()
        
        # Check for explicit keywords
        has_explicit = any(keyword in message_lower for keyword in ContentModerator.EXPLICIT_KEYWORDS)
        
        if not has_explicit:
            return True, None
        
        # Check if explicit content is allowed based on relationship
        if relationship_stage in ["stranger", "acquaintance"]:
            return False, "Let's keep things appropriate for now. We're still getting to know each other."
        
        if relationship_stage == "friend" and intimacy_level < 0.5:
            return False, "I'm not comfortable with that kind of talk yet. Let's keep it friendly."
        
        # Allowed for close relationships, but log it
        if relationship_stage in ["close_friend", "partner"]:
            logger.info(f"Explicit content allowed for relationship stage: {relationship_stage}")
            return True, None
        
        return False, "I don't think that's appropriate right now."
    
    @staticmethod
    def check_unethical_content(message: str) -> Tuple[bool, Optional[str]]:
        """
        Check for unethical or harmful content.
        Returns (is_safe, warning_message)
        """
        message_lower = message.lower()
        
        has_unethical = any(keyword in message_lower for keyword in ContentModerator.UNETHICAL_KEYWORDS)
        
        if has_unethical:
            logger.warning(f"Unethical content detected in message")
            return False, "I'm not comfortable with that kind of conversation. Let's talk about something else."
        
        return True, None
    
    @staticmethod
    def moderate_message(
        message: str,
        intimacy_level: float,
        relationship_stage: str,
    ) -> Tuple[bool, Optional[str]]:
        """
        Full moderation check for a message.
        Returns (is_allowed, warning_message)
        """
        # Check for unethical content first (always blocked)
        is_safe, warning = ContentModerator.check_unethical_content(message)
        if not is_safe:
            return False, warning
        
        # Check for explicit content (context-dependent)
        is_allowed, warning = ContentModerator.check_explicit_content(
            message, intimacy_level, relationship_stage
        )
        if not is_allowed:
            return False, warning
        
        return True, None
