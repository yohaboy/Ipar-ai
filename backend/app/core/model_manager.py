import time
from typing import List, Dict, Optional
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

class ModelManager:
    """
    Manages model health and availability.
    Implements a basic circuit breaker pattern to skip failing models for a cooldown period.
    """
    
    def __init__(self):
        # Build the model list from config
        self.models: List[str] = []
        if settings.OPENAI_MODEL:
            self.models.append(settings.OPENAI_MODEL)
            
        for fallback in settings.OPENAI_MODEL_FALLBACKS:
            if fallback not in self.models:
                self.models.append(fallback)
        
        # Health tracking: model_name -> timestamp_to_retry_after
        self.cooldowns: Dict[str, float] = {}
        self.cooldown_duration = 300  # 5 minutes cooldown for failing models
        
        self.current_index = 0
        logger.info(f"ModelManager initialized with {len(self.models)} models. Health tracking active.")

    def get_current_model(self) -> str:
        """
        Get the first available healthy model.
        Skips models currently in cooldown.
        """
        now = time.time()
        
        # Check from current_index onwards, wrapping around
        for i in range(len(self.models)):
            idx = (self.current_index + i) % len(self.models)
            model_name = self.models[idx]
            
            # If not in cooldown or cooldown expired
            if model_name not in self.cooldowns or now > self.cooldowns[model_name]:
                if model_name in self.cooldowns:
                    del self.cooldowns[model_name] # Recover model
                    logger.info(f"Model {model_name} recovered from cooldown.")
                
                self.current_index = idx # Keep pointer here for next time
                return model_name
                
        # If ALL models are in cooldown, pick the primary anyway as a last resort
        logger.error("CRITICAL: All models are in cooldown! Falling back to primary.")
        return self.models[0]

    def report_failure(self, model_name: str):
        """Put a failing model into cooldown."""
        now = time.time()
        self.cooldowns[model_name] = now + self.cooldown_duration
        logger.warning(f"Model {model_name} failed. Entering cooldown for {self.cooldown_duration}s.")
        # Increment index to try next one immediately on next request
        self.current_index = (self.current_index + 1) % len(self.models)

    def rotate_model(self) -> str:
        """Deprecated: Use report_failure + get_current_model instead for better tracking."""
        current = self.get_current_model()
        self.report_failure(current)
        return self.get_current_model()

# Singleton instance
model_manager = ModelManager()
