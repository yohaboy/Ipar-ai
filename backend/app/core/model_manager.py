from typing import List, Optional
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

class ModelManager:
    """Manages model rotation and rate limiting."""
    
    def __init__(self):
        # Start with the primary model if it's not in fallbacks, 
        # or find its index if it is.
        self.models: List[str] = []
        
        # Build the model list: Primary first, then fallbacks (deduplicated)
        if settings.OPENAI_MODEL:
            self.models.append(settings.OPENAI_MODEL)
            
        for fallback in settings.OPENAI_MODEL_FALLBACKS:
            if fallback not in self.models:
                self.models.append(fallback)
        
        self.current_index = 0
        logger.info(f"ModelManager initialized with {len(self.models)} models. Primary: {self.models[0]}")

    def get_current_model(self) -> str:
        """Get the currently active model slug."""
        return self.models[self.current_index]

    def rotate_model(self) -> str:
        """Switch to the next available model and return it."""
        self.current_index = (self.current_index + 1) % len(self.models)
        new_model = self.models[self.current_index]
        logger.warning(f"Rate limit reached or error. Rotating to next model: {new_model}")
        return new_model

# Singleton instance to share state across AIAgent and MemoryManager
model_manager = ModelManager()
