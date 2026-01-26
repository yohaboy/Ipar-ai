# Quick Start Guide - Telegram/WhatsApp-Style Chat System

## 🚀 Getting Started in 5 Minutes

### Prerequisites
- Python 3.9+
- PostgreSQL database (or Neon serverless)
- Redis (optional, for caching)
- Node.js 16+ (for frontend testing)

---

## Step 1: Backend Setup

### 1.1 Install Dependencies
```bash
cd /home/mcjohn/Projects/starter/backend
pip install -r requirements.txt
```

### 1.2 Configure Environment
Create `.env` file in `/home/mcjohn/Projects/starter/backend/`:
```env
# Database (required)
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/dbname

# For Neon serverless:
# DATABASE_URL=postgresql+asyncpg://user:password@ep-xxx.region.aws.neon.tech/dbname?sslmode=require

# Security (required)
SECRET_KEY=your-super-secret-key-change-this-in-production-min-32-chars
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=10080

# Redis (optional - for caching)
REDIS_URL=redis://localhost:6379/0

# AI Provider (required for AI responses)
GROK_API_KEY=your-grok-api-key
GROK_MODEL=grok-2-1212
GROK_BASE_URL=https://api.x.ai/v1

# CORS
BACKEND_CORS_ORIGINS=http://localhost:5173,http://localhost:3000

# Debug
DEBUG=true
```

### 1.3 Run Database Migrations
```bash
cd /home/mcjohn/Projects/starter/backend

# Check current migration status
python3 -m alembic current

# Run migrations
python3 -m alembic upgrade head
```

### 1.4 Seed Sample Data (Optional but Recommended)
```bash
# Add sample AI agents and clones
python3 scripts/seed_agents.py
```

This creates:
- 3 base AI agents (Friendly, Professional, Creative)
- 6 agent clones with different personalities
- Some online, some offline for testing

### 1.5 Start Backend Server
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Backend will be available at: http://localhost:8000

API Documentation:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

---

## Step 2: Test the API

### 2.1 Register a User
```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "SecurePassword123!",
    "age": 25
  }'
```

### 2.2 Login
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "SecurePassword123!"
  }'
```

**Save the `access_token` from the response!**

### 2.3 List Available Agents
```bash
curl http://localhost:8000/api/v1/agents \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

### 2.4 List Agent Clones
```bash
# Replace {agent_id} with an ID from step 2.3
curl http://localhost:8000/api/v1/agents/1/clones \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

### 2.5 Create a Chat
```bash
# Create a direct chat with an AI clone
curl -X POST http://localhost:8000/api/v1/chats \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{
    "chat_type": "direct",
    "participant_clone_ids": [1]
  }'
```

**Save the `id` from the response - this is your chat_id!**

### 2.6 Send a Message
```bash
# Replace {chat_id} with the ID from step 2.5
curl -X POST http://localhost:8000/api/v1/chats/1/messages \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{
    "content": "Hello! How are you today?"
  }'
```

**The AI clone will respond automatically in the background!**

### 2.7 Get Messages
```bash
curl http://localhost:8000/api/v1/chats/1/messages?page=1&page_size=50 \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

### 2.8 Test Presence Updates
```bash
# Set clone offline
curl -X PATCH http://localhost:8000/api/v1/agents/clones/1/presence \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{"is_online": false}'

# Set clone online
curl -X PATCH http://localhost:8000/api/v1/agents/clones/1/presence \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{"is_online": true}'
```

---

## Step 3: Test WebSocket (Real-time)

### Option A: Using Browser Console

1. Open http://localhost:8000/docs in your browser
2. Open browser console (F12)
3. Run this code (replace TOKEN and CHAT_ID):

```javascript
const token = 'YOUR_JWT_TOKEN';
const chatId = 1;

const ws = new WebSocket(`ws://localhost:8000/api/v1/ws?token=${token}`);

ws.onopen = () => {
  console.log('Connected!');
  // Subscribe to chat
  ws.send(JSON.stringify({
    action: 'subscribe',
    chat_id: chatId
  }));
};

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('Received:', data);
};

// Send typing indicator
ws.send(JSON.stringify({
  action: 'typing',
  chat_id: chatId,
  data: { is_typing: true }
}));
```

### Option B: Using React Component

1. Copy your JWT token
2. Open the React app (if running)
3. Use the `ChatTestComponent` at `/src/components/ChatTestComponent.tsx`
4. Paste your token and chat ID
5. Start chatting!

---

## Step 4: Frontend Setup (Optional)

### 4.1 Install Dependencies
```bash
cd /home/mcjohn/Projects/starter/frontend
npm install
```

### 4.2 Start Frontend
```bash
npm run dev
```

Frontend will be available at: http://localhost:5173

### 4.3 Add Chat Component to Your App

In `src/App.tsx`:
```typescript
import ChatTestComponent from './components/ChatTestComponent';

function App() {
  return (
    <div>
      <ChatTestComponent />
    </div>
  );
}

export default App;
```

---

## Common Workflows

### Create a Group Chat
```bash
curl -X POST http://localhost:8000/api/v1/chats \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "chat_type": "group",
    "title": "AI Discussion Group",
    "participant_clone_ids": [1, 2, 3]
  }'
```

### Create a Custom Agent
```bash
curl -X POST http://localhost:8000/api/v1/agents \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "My Custom Agent",
    "description": "A specialized AI assistant",
    "personality_archetype": "helpful",
    "humor_style": "witty",
    "affection_level": 0.6,
    "playfulness": 0.5,
    "emotional_sensitivity": 0.7,
    "system_prompt": "You are a helpful assistant specialized in..."
  }'
```

### Create a Clone with Custom Personality
```bash
curl -X POST http://localhost:8000/api/v1/agents/1/clones \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "clone_name": "Serious Version",
    "clone_description": "A more serious variant",
    "personality_variation": "Very serious and formal",
    "affection_modifier": -0.3,
    "playfulness_modifier": -0.3,
    "auto_respond_when_offline": true,
    "offline_message": "I am currently offline. I will respond when I return."
  }'
```

---

## Troubleshooting

### Database Connection Issues
```bash
# Test database connection
python3 -c "from app.db.session import engine; import asyncio; asyncio.run(engine.connect())"
```

### Migration Issues
```bash
# Reset migrations (CAUTION: Deletes all data!)
python3 -m alembic downgrade base
python3 -m alembic upgrade head
```

### Redis Not Working
Redis is optional. If you don't have Redis:
1. Leave `REDIS_URL` empty in `.env`
2. The app will work without caching (slightly slower)

### AI Not Responding
Check:
1. Clone is online: `is_online: true`
2. GROK_API_KEY is set in `.env`
3. Check backend logs for errors

### WebSocket Connection Fails
1. Verify JWT token is valid (not expired)
2. Check CORS settings in `.env`
3. Ensure backend is running

---

## Performance Tips

### For Production

1. **Enable Redis**: Significantly improves presence and message fetching
2. **Use Neon Serverless**: Auto-scales with your load
3. **Enable Connection Pooling**: Already configured (10 connections, 20 overflow)
4. **Add Indexes**: Already included in migrations
5. **Rate Limiting**: Already enabled with slowapi

### Monitoring

```bash
# Check active connections
curl http://localhost:8000/health

# View logs
tail -f logs/app.log  # If logging to file
```

---

## Next Steps

1. **Read Full Documentation**: See `CHAT_SYSTEM_DOCUMENTATION.md`
2. **Customize AI Responses**: Modify `app/agents/ai_agent.py`
3. **Add Features**: Message reactions, file uploads, etc.
4. **Deploy**: Use Docker, AWS, or Vercel

---

## Quick Reference

### API Endpoints
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/auth/register` | POST | Register new user |
| `/api/v1/auth/login` | POST | Login and get token |
| `/api/v1/agents` | GET | List agents |
| `/api/v1/agents` | POST | Create agent |
| `/api/v1/agents/{id}/clones` | POST | Create clone |
| `/api/v1/agents/clones/{id}/presence` | PATCH | Update presence |
| `/api/v1/chats` | POST | Create chat |
| `/api/v1/chats` | GET | List user's chats |
| `/api/v1/chats/{id}/messages` | GET | Get messages (paginated) |
| `/api/v1/chats/{id}/messages` | POST | Send message |
| `/api/v1/ws` | WS | WebSocket connection |

### Environment Variables
| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | Yes | PostgreSQL connection string |
| `SECRET_KEY` | Yes | JWT secret (min 32 chars) |
| `GROK_API_KEY` | Yes | AI provider API key |
| `REDIS_URL` | No | Redis connection string |
| `DEBUG` | No | Enable debug mode |

---

## Support

- **Documentation**: `CHAT_SYSTEM_DOCUMENTATION.md`
- **API Docs**: http://localhost:8000/docs
- **Logs**: Check terminal output or log files

Happy coding! 🚀
