# AI Partner Chatbot Platform

A production-ready, scalable AI partner chatbot platform with realistic human behavior simulation, ethical boundaries, and relationship evolution mechanics.

## 🌟 Features

### Core Functionality
- **Telegram/WhatsApp-Style Chat System**: Multi-chat support with real-time messaging
- **AI Agent Replica Clones**: Create multiple independent instances of AI agents
- **Real-Time Communication**: WebSocket support for instant message delivery
- **Presence System**: Online/offline status with "last seen" timestamps
- **Efficient Pagination**: Optimized message fetching with caching
- **Realistic AI Behavior**: AI starts as a stranger and evolves naturally over time
- **Relationship Evolution**: Gradual progression from stranger → acquaintance → friend → close friend → partner
- **Age-Based Personalities**: AI adapts communication style based on age (Gen Z, Millennial, Mature)
- **Memory System**: AI learns user preferences, traits, and conversation style incrementally
- **Safety Features**: Hard age validation (18+), content moderation, ethical boundary enforcement
- **Rejection Logic**: Realistic rejection probability based on user behavior and relationship metrics

### Technical Stack
- **Backend**: FastAPI (async), SQLAlchemy 2.0, PostgreSQL, Alembic migrations
- **Frontend**: React 18, TypeScript, Vite, TailwindCSS, Zustand
- **AI**: OpenAI GPT integration with dynamic prompt building
- **Deployment**: Docker Compose for easy setup

## 📋 Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL 15+ (or use Docker)
- Redis (optional, for caching)
- OpenAI API key (or Grok API key)

## 🚀 Quick Start

### 1. Clone and Setup Environment

```bash
cd /home/mcjohn/Projects/starter

# Backend setup
cd backend
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
```

### 2. Using Docker (Recommended)

```bash
# From project root
docker-compose up --build
```

This will start:
- PostgreSQL on port 5432
- Backend API on port 8000
- Frontend on port 5173

### 3. Manual Setup (Alternative)

#### Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Start server
uvicorn app.main:app --reload
```

#### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

## 🔧 Configuration

### Environment Variables

Create `backend/.env` from `backend/.env.example`:

```env
# Database
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/ai_partner_db

# JWT
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=10080

# OpenAI
OPENAI_API_KEY=sk-your-api-key-here
OPENAI_MODEL=gpt-4-turbo-preview

# API
DEBUG=True
```

## 📚 API Documentation

Once the backend is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Key Endpoints

#### Authentication
- `POST /api/v1/auth/register` - Register with age validation
- `POST /api/v1/auth/login` - Login and get JWT token

#### Chat (Legacy - Single User)
- `POST /api/v1/chat/message` - Send message and get AI response
- `GET /api/v1/chat/history` - Get paginated chat history

#### Multi-Chat System (New)
- `POST /api/v1/chats` - Create a new chat room
- `GET /api/v1/chats` - List user's chats
- `GET /api/v1/chats/{id}/messages` - Get paginated messages
- `POST /api/v1/chats/{id}/messages` - Send message in chat
- `WS /api/v1/ws` - WebSocket for real-time updates

#### AI Agents & Clones
- `POST /api/v1/agents` - Create base AI agent
- `GET /api/v1/agents` - List all agents
- `POST /api/v1/agents/{id}/clones` - Create agent clone
- `GET /api/v1/agents/{id}/clones` - List agent clones
- `PATCH /api/v1/agents/clones/{id}/presence` - Update online/offline status

#### Profile
- `GET /api/v1/ai/profile` - Get AI personality profile
- `GET /api/v1/user/memory` - View what AI has learned about you
- `GET /api/v1/user/last-seen` - Get last seen status

## 📖 Documentation

- **[Quick Start Guide](QUICKSTART.md)** - Get up and running in 5 minutes
- **[Chat System Documentation](CHAT_SYSTEM_DOCUMENTATION.md)** - Complete architecture guide
- **[Implementation Summary](IMPLEMENTATION_SUMMARY.md)** - Feature overview and checklist

## 🏗️ Architecture

### Backend Structure

```
backend/
├── app/
│   ├── api/              # API endpoints
│   │   ├── auth.py       # Authentication
│   │   ├── chat.py       # Chat messaging
│   │   └── user.py       # User/profile management
│   ├── core/             # Core configuration
│   │   ├── config.py     # Settings
│   │   ├── security.py   # JWT & auth
│   │   └── logging.py    # Structured logging
│   ├── models/           # SQLAlchemy models
│   │   ├── user.py
│   │   ├── ai_profile.py
│   │   ├── user_memory.py
│   │   └── message.py
│   ├── schemas/          # Pydantic schemas
│   ├── agents/           # AI orchestration
│   │   ├── ai_agent.py           # Main AI agent
│   │   ├── prompt_builder.py     # Dynamic prompts
│   │   └── relationship_engine.py # Relationship logic
│   ├── memory/           # Learning system
│   │   └── memory_manager.py
│   ├── moderation/       # Safety layer
│   │   └── content_moderator.py
│   └── db/               # Database session
├── alembic/              # Database migrations
└── tests/                # Unit & integration tests
```

### Frontend Structure

```
frontend/
├── src/
│   ├── api/              # API client layer
│   │   ├── client.ts     # Axios with JWT
│   │   ├── auth.ts
│   │   ├── chat.ts
│   │   └── profile.ts
│   ├── store/            # Zustand state management
│   │   ├── authStore.ts
│   │   ├── chatStore.ts
│   │   └── profileStore.ts
│   ├── components/       # React components
│   │   ├── auth/         # Login, Register
│   │   ├── chat/         # Chat UI components
│   │   └── profile/      # Profile displays
│   ├── pages/            # Page components
│   │   ├── ChatPage.tsx
│   │   └── ProfilePage.tsx
│   └── App.tsx           # Main app with routing
```

## 🎯 Key Features Explained

### Age Validation
- **Hard requirement**: Users and AI must be 18+
- Validation at registration with clear error messages
- Age jokes are detected and handled humorously

### Relationship Evolution
- **Intimacy levels**: 0.0 (stranger) to 1.0 (partner)
- **Trust score**: Builds with positive interactions
- **Aggression tracking**: Negative behavior is logged
- **Rejection risk**: Calculated based on behavior patterns

### AI Personality
- **Age-based communication**: Gen Z (18-24), Millennial (25-34), Mature (35+)
- **Personality traits**: Archetype, humor style, affection level, playfulness
- **Dynamic prompts**: Built based on relationship stage and user memory

### Content Moderation
- **Explicit content**: Blocked early, allowed later based on intimacy
- **Unethical content**: Always discouraged and logged
- **Boundary enforcement**: AI maintains appropriate boundaries

## 🧪 Testing

### Backend Tests

```bash
cd backend
pytest tests/ -v
```

### Frontend Build

```bash
cd frontend
npm run build
```

## 🐳 Docker Commands

```bash
# Start all services
docker-compose up

# Rebuild and start
docker-compose up --build

# Stop services
docker-compose down

# View logs
docker-compose logs -f backend
docker-compose logs -f frontend

# Run migrations in container
docker-compose exec backend alembic upgrade head
```

## 📝 Database Migrations

### Create a new migration

```bash
cd backend
alembic revision --autogenerate -m "Description of changes"
```

### Apply migrations

```bash
alembic upgrade head
```

### Rollback

```bash
alembic downgrade -1
```

## 🔒 Security Considerations

1. **Change SECRET_KEY** in production
2. **Use environment variables** for sensitive data
3. **Enable HTTPS** in production
4. **Rate limiting** is configured (60 requests/minute)
5. **JWT tokens** expire after 7 days

## 🚀 Production Deployment

### Backend

1. Set `DEBUG=False` in `.env`
2. Use a strong `SECRET_KEY`
3. Configure proper PostgreSQL instance
4. Use a production ASGI server (already using Uvicorn)
5. Set up reverse proxy (Nginx)

### Frontend

```bash
cd frontend
npm run build
# Serve dist/ folder with Nginx or similar
```

## 📊 Monitoring

The backend uses structured JSON logging. In production, integrate with:
- **Log aggregation**: ELK Stack, Datadog, CloudWatch
- **Metrics**: Prometheus + Grafana
- **Error tracking**: Sentry

## 🤝 Contributing

This is an MVP. Future enhancements:
- WebSocket support for real-time messaging
- Redis caching for user memory
- Multiple AI provider support
- Voice/video chat capabilities
- Mobile app (React Native)

## 📄 License

MIT License - feel free to use for your projects

## 🆘 Troubleshooting

### Database connection errors
- Ensure PostgreSQL is running
- Check `DATABASE_URL` in `.env`
- Verify migrations are applied: `alembic upgrade head`

### OpenAI API errors
- Verify `OPENAI_API_KEY` is set correctly
- Check API quota and billing
- Ensure model name is correct

### Frontend can't connect to backend
- Check backend is running on port 8000
- Verify CORS settings in `backend/app/core/config.py`
- Check browser console for errors

## 📞 Support

For issues or questions:
1. Check the API documentation at `/docs`
2. Review logs: `docker-compose logs`
3. Verify environment variables are set correctly

---

Built with ❤️ using FastAPI, React, and OpenAI
