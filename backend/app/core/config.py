from typing import List
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )
    
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/db"
    DATABASE_ECHO: bool = False
    
    # Redis
    REDIS_URL: str = ""
    
    # JWT Authentication
    SECRET_KEY: str = "secret-key-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080  # 7 days
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/api/v1/auth/google/callback"
    FRONTEND_URL: str = "http://localhost:5173"
    
    # AI Provider
    AI_PROVIDER: str = "grok"  # "openai", "grok", "anthropic"
    
    # OpenAI Configuration
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4-turbo-preview"
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    
    # Grok Configuration
    GROK_API_KEY: str = ""
    GROK_MODEL: str = "grok-2-1212"
    GROK_BASE_URL: str = "https://api.x.ai/v1"
    GROK_MODEL_FALLBACKS: List[str] = [
        "grok-2-vision-1212",
        "grok-beta"
    ]
    
    # Anthropic Configuration
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-3-opus-20240229"
    
    # AI Generation Parameters
    AI_TEMPERATURE: float = 0.8
    AI_MAX_TOKENS: int = 150
    AI_TOP_P: float = 1.0
    
    # API Configuration
    API_V1_PREFIX: str = "/api/v1"
    PROJECT_NAME: str = "AI Partner Chatbot"
    DEBUG: bool = True
    
    # CORS
    #BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://localhost:3000"]
    
    #@field_validator("BACKEND_CORS_ORIGINS", mode="before")
    #@classmethod
    #def assemble_cors_origins(cls, v: str | List[str]) -> List[str]:
    #    """Parse CORS origins from string or list."""
    #    if isinstance(v, str):
    #        return [i.strip() for i in v.split(",")]
    #    return v
    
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
    
    # Memory System (Aggressive Token Optimization)
    SHORT_TERM_MEMORY_LIMIT: int = 30  # Number of recent messages for analysis
    PROMPT_HISTORY_LIMIT: int = 20     # Number of recent messages included in direct prompt
    LONG_TERM_MEMORY_CONFIDENCE_THRESHOLD: float = 0.7
    EPISODIC_MEMORY_IMPORTANCE_THRESHOLD: float = 0.6
    MEMORY_UPDATE_BATCH_SIZE: int = 10
    PERSONALITY_EVOLUTION_RATE: float = 0.05  # How fast traits change
    
    # Group Chat
    GROUP_AGENT_COUNT: int = 4
    GROUP_MAX_RESPONSES_PER_USER_MESSAGE: int = 2
    GROUP_AGENT_RESPONSE_PROBABILITY: float = 0.3  # When user not speaking
    GROUP_TURN_DELAY_MIN: float = 5.0  # seconds
    GROUP_TURN_DELAY_MAX: float = 10.0  # seconds
    PERSONAL_TURN_DELAY_MIN: float = 5.0  # seconds
    PERSONAL_TURN_DELAY_MAX: float = 15.0  # seconds
    MAX_CONSECUTIVE_AGENT_MESSAGES: int = 5 # Stop agent-to-agent chains after this


# Global settings instance
settings = Settings()
