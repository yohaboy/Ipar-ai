"""
Application configuration using Pydantic Settings.
Loads configuration from environment variables.
"""
from typing import List
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )
    
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/ai_partner_db"
    DATABASE_ECHO: bool = False
    
    # Redis (optional - for caching presence and messages)
    REDIS_URL: str = ""  # e.g., "redis://localhost:6379/0"
    
    # JWT Authentication
    SECRET_KEY: str = "your-secret-key-change-this-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080  # 7 days
    
    # AI Provider
    GROK_API_KEY: str = ""
    GROK_MODEL: str = "grok-2-1212"
    GROK_BASE_URL: str = "https://api.x.ai/v1"
    GROK_MODEL_FALLBACKS: List[str] = [
        "grok-2-vision-1212",
        "grok-beta"
    ]
    
    # API Configuration
    API_V1_PREFIX: str = "/api/v1"
    PROJECT_NAME: str = "AI Partner Chatbot"
    DEBUG: bool = True
    
    # CORS
    BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://localhost:3000"]
    
    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: str | List[str]) -> List[str]:
        """Parse CORS origins from string or list."""
        if isinstance(v, str):
            return [i.strip() for i in v.split(",")]
        return v
    
    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60
    
    # Age Validation
    MINIMUM_USER_AGE: int = 18
    MINIMUM_AI_AGE: int = 18
    
    # Horizontal Scaling
    INSTANCE_ID: str = "api_1"  # Unique identifier for this instance
    
    # Monitoring
    PROMETHEUS_ENABLED: bool = False
    SENTRY_DSN: str = ""  # Sentry error tracking
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"  # "json" or "console"
    
    # WebSocket
    WS_HEARTBEAT_INTERVAL: int = 30  # seconds
    WS_MAX_CONNECTIONS_PER_USER: int = 5
    
    # Message Delivery
    OFFLINE_MESSAGE_RETENTION_DAYS: int = 30
    MAX_OFFLINE_MESSAGES_PER_USER: int = 1000
    
    # AI Agent
    AGENT_RESPONSE_TIMEOUT: int = 30  # seconds
    AGENT_MAX_RETRIES: int = 3


# Global settings instance
settings = Settings()
