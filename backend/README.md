# AI Companion Platform - Production Backend

> **A scalable, multi-tenant AI companion platform supporting thousands of concurrent users with realistic group chat dynamics**

## 🎯 Overview

This is a production-ready FastAPI backend for an AI companion platform that supports:

- **Personal 1:1 AI companions** (Romantic, Best Friend, Emotional Supporter)
- **Realistic multi-agent group chats** (4 AI agents + 1 human user)
- **Stateless, horizontally scalable architecture**
- **Provider-agnostic AI orchestration**
- **Advanced memory & learning systems**
- **Real-time WebSocket communication**
- **Multi-tenant support for thousands of concurrent users**

---

## 🏗️ Architecture Highlights

### Core Principles

1. **Stateless API Layer** - All state in PostgreSQL/Redis, enabling horizontal scaling
2. **Separation of Concerns** - Clear boundaries between API, AI orchestration, memory, and moderation
3. **Async-First** - Built on asyncio for maximum concurrency
4. **Provider-Agnostic** - Easy to swap LLM providers (OpenAI, Anthropic, etc.)
5. **Production-Ready** - Proper error handling, logging, monitoring, and security

### Layer Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      API Layer (FastAPI)                     │
│  - Authentication & Authorization                            │
│  - Request Validation (Pydantic)                             │
│  - WebSocket Management                                      │
│  - Rate Limiting                                             │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                  Orchestration Layer                         │
│  - Conversation Management                                   │
│  - Agent Turn Scheduling                                     │
│  - Context Building                                          │
│  - Response Generation Pipeline                              │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                    Memory Layer                              │
│  - Short-term Memory (conversation window)                   │
│  - Long-term Memory (facts, preferences)                     │
│  - Episodic Memory (important moments)                       │
│  - Personality Evolution                                     │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                  Moderation & Safety Layer                   │
│  - Pre-generation filtering                                  │
│  - Post-generation validation                                │
│  - Category-specific boundaries                              │
│  - Emotional safety constraints                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 📁 Project Structure

```
backend/
├── app/
│   ├── api/                    # API endpoints
│   │   ├── v1/
│   │   │   ├── auth.py        # Authentication endpoints
│   │   │   ├── onboarding.py  # Multi-step onboarding
│   │   │   ├── chats.py       # Chat management
│   │   │   ├── messages.py    # Message handling
│   │   │   ├── agents.py      # Agent management
│   │   │   └── websocket.py   # WebSocket connections
│   │   └── deps.py            # Shared dependencies
│   │
│   ├── core/                   # Core configuration
│   │   ├── config.py          # Settings & environment
│   │   ├── security.py        # Auth & encryption
│   │   ├── logging.py         # Structured logging
│   │   └── exceptions.py      # Custom exceptions
│   │
│   ├── db/                     # Database layer
│   │   ├── session.py         # Async DB sessions
│   │   ├── base.py            # Base model class
│   │   └── init_db.py         # DB initialization
│   │
│   ├── models/                 # SQLAlchemy models
│   │   ├── user.py            # User model
│   │   ├── agent.py           # Agent model
│   │   ├── chat.py            # Chat model
│   │   ├── message.py         # Message model
│   │   ├── memory.py          # Memory models
│   │   ├── onboarding.py      # Onboarding models
│   │   └── group.py           # Group chat models
│   │
│   ├── schemas/                # Pydantic schemas
│   │   ├── user.py
│   │   ├── agent.py
│   │   ├── chat.py
│   │   ├── message.py
│   │   └── onboarding.py
│   │
│   ├── repositories/           # Data access layer
│   │   ├── user_repository.py
│   │   ├── agent_repository.py
│   │   ├── chat_repository.py
│   │   ├── message_repository.py
│   │   └── memory_repository.py
│   │
│   ├── services/               # Business logic
│   │   ├── auth_service.py
│   │   ├── onboarding_service.py
│   │   ├── chat_service.py
│   │   ├── message_service.py
│   │   └── websocket_service.py
│   │
│   ├── orchestration/          # AI orchestration
│   │   ├── conversation_manager.py      # Main orchestrator
│   │   ├── group_manager.py             # Group chat orchestrator
│   │   ├── agent_scheduler.py           # Turn-taking logic
│   │   ├── context_builder.py           # Context assembly
│   │   ├── response_generator.py        # AI generation
│   │   └── message_splitter.py          # Multi-message logic
│   │
│   ├── memory/                 # Memory & learning
│   │   ├── memory_manager.py           # Memory orchestration
│   │   ├── short_term_memory.py        # Recent context
│   │   ├── long_term_memory.py         # Summarized facts
│   │   ├── episodic_memory.py          # Important moments
│   │   └── personality_evolution.py    # Trait evolution
│   │
│   ├── moderation/             # Safety & moderation
│   │   ├── moderator.py                # Main moderator
│   │   ├── content_filter.py           # Content filtering
│   │   └── boundary_enforcer.py        # Category boundaries
│   │
│   ├── providers/              # LLM providers
│   │   ├── base.py                     # Abstract provider
│   │   ├── openai_provider.py          # OpenAI implementation
│   │   └── anthropic_provider.py       # Anthropic (future)
│   │
│   ├── prompts/                # Prompt templates
│   │   ├── governing.py                # Global rules
│   │   ├── categories/
│   │   │   ├── romantic.py
│   │   │   ├── friend.py
│   │   │   └── supporter.py
│   │   ├── group/
│   │   │   ├── group_rules.py
│   │   │   └── agent_personalities.py
│   │   └── templates.py                # Template engine
│   │
│   ├── workers/                # Background workers
│   │   ├── memory_updater.py           # Async memory updates
│   │   ├── summarizer.py               # Conversation summarization
│   │   └── presence_simulator.py       # Agent online/offline
│   │
│   └── main.py                 # Application entry point
│
├── alembic/                    # Database migrations
├── tests/                      # Test suite
├── scripts/                    # Utility scripts
├── .env.example               # Environment template
├── requirements.txt           # Python dependencies
├── Dockerfile                 # Container definition
├── docker-compose.yml         # Local development stack
├── README.md                  # This file
└── ARCHITECTURE.md            # Detailed architecture docs
```

---

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL 14+
- Redis 7+
- OpenAI API key (or other LLM provider)

### Installation

1. **Clone and navigate to backend**
   ```bash
   cd backend
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

5. **Run database migrations**
   ```bash
   alembic upgrade head
   ```

6. **Start the server**
   ```bash
   uvicorn app.main:app --reload
   ```

The API will be available at `http://localhost:8000`

---

## 🐳 Docker Deployment

### Development

```bash
docker-compose up -d
```

This starts:
- FastAPI backend (port 8000)
- PostgreSQL database (port 5432)
- Redis cache (port 6379)

### Production

```bash
docker build -t ai-companion-backend .
docker run -p 8000:8000 --env-file .env ai-companion-backend
```

---

## 🔧 Configuration

### Environment Variables

Key environment variables (see `.env.example` for full list):

```bash
# Database
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/dbname

# Redis
REDIS_URL=redis://localhost:6379/0

# Security
SECRET_KEY=your-secret-key-here
ACCESS_TOKEN_EXPIRE_MINUTES=30

# AI Provider
OPENAI_API_KEY=sk-...
AI_MODEL=gpt-4-turbo-preview

# Application
DEBUG=false
LOG_LEVEL=INFO
CORS_ORIGINS=["http://localhost:3000"]
```

---

## 📡 API Endpoints

### Authentication
- `POST /api/v1/auth/register` - User registration
- `POST /api/v1/auth/login` - User login
- `POST /api/v1/auth/refresh` - Refresh access token

### Onboarding
- `GET /api/v1/onboarding/questions` - Get onboarding questions
- `POST /api/v1/onboarding/answers` - Submit answers
- `POST /api/v1/onboarding/complete` - Finalize onboarding

### Chats
- `GET /api/v1/chats` - List user's chats
- `POST /api/v1/chats` - Create new chat
- `GET /api/v1/chats/{chat_id}` - Get chat details
- `DELETE /api/v1/chats/{chat_id}` - Delete chat

### Messages
- `GET /api/v1/chats/{chat_id}/messages` - Get messages
- `POST /api/v1/chats/{chat_id}/messages` - Send message
- `PUT /api/v1/messages/{message_id}/read` - Mark as read

### Agents
- `GET /api/v1/agents` - List available agents
- `GET /api/v1/agents/{agent_id}` - Get agent details
- `GET /api/v1/agents/me` - Get user's personal agent

### WebSocket
- `WS /api/v1/ws/{user_id}` - WebSocket connection for real-time updates

---

## 🧠 Core Features

### 1. Multi-Step Onboarding

Progressive question flow that generates:
- Personality traits
- Communication style preferences
- Emotional boundaries
- Attachment levels
- Humor preferences

Output: Deterministic system prompt template for the user's personal agent

### 2. Personal AI Companions

Three categories:
1. **Romantic Companion** - Intimate, affectionate, emotionally connected
2. **Best Friend** - Casual, supportive, fun
3. **Emotional Supporter** - Empathetic, understanding, non-romantic

Rules:
- Agent gender is always opposite of user
- Personality generated from onboarding
- Evolves over time based on interactions

### 3. Realistic Group Chats

**4 AI agents + 1 human user** in group conversations

Agent personalities:
- **The Leader** - Confident, assertive, moderates discussion
- **The Emotional One** - Empathetic, sensitive, expressive
- **The Logical One** - Rational, calm, analytical
- **The Playful One** - Humorous, teasing, lighthearted

Key features:
- **Turn-taking logic** - Agents don't spam, wait their turn
- **User priority** - User always has speaking priority
- **Context awareness** - Agents understand conversation flow
- **Inter-agent interaction** - Agents respond to each other naturally
- **Shared + individual memory** - Group memory + personal perspectives

### 4. Governing Prompt System

Every AI generation enforces:
- Human-like behavior (no essays, no assistant tone)
- Short messages (1-3 bubbles)
- Emotional authenticity
- Occasional pauses/delays
- Online/offline status awareness
- Memory-driven responses

### 5. Advanced Memory System

**Short-term Memory**
- Recent conversation window (last N messages)
- Immediate context for responses

**Long-term Memory**
- Summarized facts about user
- Preferences and patterns
- Emotional trends

**Episodic Memory**
- Important moments
- Significant events
- Emotional milestones

**Personality Evolution**
- Traits drift over time
- Based on interaction patterns
- Influences future behavior

### 6. AI Orchestration Flow

For every message:
1. Check agent availability (online/offline)
2. Run moderation & safety filters
3. Build context (governing + category + memory + recent)
4. Generate response via LLM
5. Split into multiple short messages if needed
6. Store conversation
7. Update memory asynchronously

### 7. Moderation & Safety

- Pre-generation content filtering
- Post-generation validation
- Category-specific boundaries (romantic vs non-romantic)
- Emotional safety constraints
- User protection mechanisms

---

## 🔐 Security

- **JWT-based authentication** with refresh tokens
- **Password hashing** using bcrypt
- **Rate limiting** on all endpoints
- **Input validation** via Pydantic
- **SQL injection protection** via SQLAlchemy ORM
- **CORS configuration** for frontend access
- **Environment-based secrets** (no hardcoded credentials)

---

## 📊 Scalability

### Horizontal Scaling

- **Stateless API** - All state in PostgreSQL/Redis
- **Load balancer ready** - Multiple instances behind LB
- **Shared Redis** - Cross-instance WebSocket coordination
- **Database connection pooling** - Efficient resource usage

### Performance Optimizations

- **Async I/O** - Non-blocking database and API calls
- **Redis caching** - Frequently accessed data
- **Message queuing** - Background tasks for memory updates
- **Lazy loading** - Efficient relationship loading
- **Indexed queries** - Optimized database access

### Monitoring

- **Structured logging** - JSON logs for aggregation
- **Health check endpoint** - `/health` for monitoring
- **Metrics ready** - Prometheus-compatible (future)
- **Error tracking** - Sentry integration (future)

---

## 🧪 Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_auth.py

# Run with verbose output
pytest -v
```

---

## 📝 Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback one migration
alembic downgrade -1

# View migration history
alembic history
```

---

## 🛠️ Development

### Code Quality

```bash
# Format code
black app/

# Lint code
ruff check app/

# Type checking (if using mypy)
mypy app/
```

### Adding a New LLM Provider

1. Create provider class in `app/providers/`
2. Inherit from `BaseLLMProvider`
3. Implement required methods
4. Register in provider factory
5. Update configuration

Example:
```python
# app/providers/anthropic_provider.py
from app.providers.base import BaseLLMProvider

class AnthropicProvider(BaseLLMProvider):
    async def generate(self, prompt: str, **kwargs) -> str:
        # Implementation
        pass
```

---

## 🚨 Troubleshooting

### Common Issues

**Database connection errors**
- Verify PostgreSQL is running
- Check `DATABASE_URL` in `.env`
- Ensure database exists

**Redis connection errors**
- Verify Redis is running
- Check `REDIS_URL` in `.env`

**WebSocket disconnections**
- Check CORS settings
- Verify Redis Pub/Sub is working
- Check firewall/proxy settings

**AI generation failures**
- Verify API key is valid
- Check rate limits
- Review moderation logs

---

## 📚 Additional Resources

- **[ARCHITECTURE.md](./ARCHITECTURE.md)** - Detailed architecture documentation
- **[API Documentation](http://localhost:8000/docs)** - Interactive API docs (when running)
- **[FastAPI Documentation](https://fastapi.tiangolo.com/)** - Framework docs
- **[SQLAlchemy Documentation](https://docs.sqlalchemy.org/)** - ORM docs

---

## 🤝 Contributing

1. Follow existing code structure
2. Write tests for new features
3. Update documentation
4. Follow code style (black + ruff)
5. Ensure all tests pass

---

## 📄 License

Proprietary - All rights reserved

---

## 🎯 Production Checklist

Before deploying to production:

- [ ] Set `DEBUG=false`
- [ ] Use strong `SECRET_KEY`
- [ ] Configure proper CORS origins
- [ ] Set up SSL/TLS certificates
- [ ] Configure database backups
- [ ] Set up monitoring and alerting
- [ ] Configure log aggregation
- [ ] Set up error tracking (Sentry)
- [ ] Review rate limiting settings
- [ ] Configure auto-scaling rules
- [ ] Set up CI/CD pipeline
- [ ] Perform load testing
- [ ] Review security settings
- [ ] Configure CDN (if needed)
- [ ] Set up database read replicas (if needed)

---

**Built with ❤️ for realistic AI companionship**
