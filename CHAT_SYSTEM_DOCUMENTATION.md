# Telegram/WhatsApp-Style Chat System with AI Agent Clones

## Architecture Overview

This implementation provides a production-ready, scalable chat system inspired by Telegram and WhatsApp, featuring:

### Core Features
- **Multi-chat support**: Users can participate in multiple direct and group chats
- **AI Agent Replica Clones**: Create multiple independent instances of base AI agents
- **Real-time messaging**: WebSocket support for instant message delivery
- **Presence system**: Online/offline status with "last seen" timestamps
- **Efficient message fetching**: Pagination and incremental loading
- **Message threading**: Support for replies and nested conversations
- **Scalable architecture**: Indexed queries, connection pooling, async operations

### Technology Stack
- **Backend**: FastAPI with async/await support
- **Database**: PostgreSQL (Neon serverless) with SQLAlchemy ORM
- **Migrations**: Alembic for database schema management
- **Real-time**: WebSockets for live updates
- **Caching**: Redis (optional) for presence and message caching
- **Background Tasks**: APScheduler for simulating AI presence changes

---

## Database Schema

### New Tables

#### 1. **agents**
Base AI personalities that can be cloned
- `id`: Primary key
- `name`: Agent name
- `description`: Agent description
- `personality_archetype`, `humor_style`: Personality traits
- `affection_level`, `playfulness`, `emotional_sensitivity`: Trait values (0.0-1.0)
- `system_prompt`: Custom AI system prompt
- `created_at`, `updated_at`: Timestamps

#### 2. **agent_clones**
Independent instances of base agents with presence tracking
- `id`: Primary key
- `base_agent_id`: Foreign key to agents
- `clone_name`: Clone-specific name
- `personality_variation`: Description of personality differences
- `affection_modifier`, `playfulness_modifier`: Trait modifiers (-0.3 to +0.3)
- `is_online`: Current online status
- `last_seen`: Last activity timestamp
- `auto_respond_when_offline`: Whether to respond when offline
- `offline_message`: Custom offline message
- `created_at`, `updated_at`: Timestamps

**Indexes**: `base_agent_id`, `clone_name`, `is_online`, `last_seen`

#### 3. **chats**
Chat rooms (direct or group conversations)
- `id`: Primary key
- `chat_type`: 'direct' or 'group'
- `title`: Chat title (for group chats)
- `is_active`: Active status
- `created_at`, `updated_at`, `last_message_at`: Timestamps

**Indexes**: `created_at`, `is_active`, `last_message_at`

#### 4. **chat_participants**
Links users and AI clones to chats
- `id`: Primary key
- `chat_id`: Foreign key to chats
- `participant_type`: 'user' or 'ai_clone'
- `user_id`: Foreign key to users (nullable)
- `agent_clone_id`: Foreign key to agent_clones (nullable)
- `display_name`: Optional display name override
- `joined_at`: Join timestamp
- `is_active`: Active status

**Constraints**: Unique (chat_id, user_id), Unique (chat_id, agent_clone_id)
**Indexes**: `chat_id`, `participant_type`, `user_id`, `agent_clone_id`

#### 5. **chat_messages**
Individual messages in chats
- `id`: Primary key
- `chat_id`: Foreign key to chats
- `sender_participant_id`: Foreign key to chat_participants
- `content`: Message text
- `timestamp`: Message timestamp
- `is_edited`, `edited_at`: Edit tracking
- `parent_message_id`: For threading/replies
- `is_delivered`: Delivery status

**Composite Indexes**: 
- `(chat_id, timestamp)`: For efficient pagination
- `(chat_id, sender_participant_id)`: For filtering by sender

---

## Backend Implementation

### API Endpoints

#### Agents Management (`/api/v1/agents`)

**Base Agents**:
- `POST /agents` - Create a new base AI agent
- `GET /agents` - List all agents (paginated)
- `GET /agents/{agent_id}` - Get specific agent
- `PATCH /agents/{agent_id}` - Update agent
- `DELETE /agents/{agent_id}` - Delete agent (cascades to clones)

**Agent Clones**:
- `POST /agents/{agent_id}/clones` - Create a clone of an agent
- `GET /agents/{agent_id}/clones` - List all clones of an agent
- `GET /agents/clones/{clone_id}` - Get specific clone with base agent info
- `PATCH /agents/clones/{clone_id}` - Update clone properties
- `PATCH /agents/clones/{clone_id}/presence` - Update online/offline status
- `DELETE /agents/clones/{clone_id}` - Delete a clone

#### Chats (`/api/v1/chats`)

**Chat Rooms**:
- `POST /chats` - Create a new chat (direct or group)
- `GET /chats` - List user's chats (ordered by last_message_at)
- `GET /chats/{chat_id}` - Get chat details with participants

**Messages**:
- `GET /chats/{chat_id}/messages?page=1&page_size=50` - Get paginated messages
- `POST /chats/{chat_id}/messages` - Send a message (triggers AI responses)

#### WebSocket (`/api/v1/ws`)

**Connection**: `ws://localhost:8000/api/v1/ws?token=<JWT_TOKEN>`

**Client → Server Messages**:
```json
{
  "action": "subscribe",
  "chat_id": 1
}
```

```json
{
  "action": "typing",
  "chat_id": 1,
  "data": {"is_typing": true}
}
```

**Server → Client Messages**:
```json
{
  "type": "message",
  "data": {
    "id": 123,
    "chat_id": 1,
    "content": "Hello!",
    "sender_type": "ai_clone",
    "sender_name": "Assistant Clone 1",
    "timestamp": "2026-01-26T23:00:00"
  }
}
```

```json
{
  "type": "presence",
  "data": {
    "clone_id": 5,
    "is_online": false,
    "last_seen": "2026-01-26T22:30:00"
  }
}
```

### Services

#### RedisService (`app/services/redis_service.py`)
- Caches presence status with 1-hour TTL
- Caches recent messages with 5-minute TTL
- Tracks active WebSocket connections
- Gracefully degrades if Redis unavailable

#### WebSocketManager (`app/services/websocket_manager.py`)
- Manages active WebSocket connections per user
- Handles chat room subscriptions
- Broadcasts messages to chat participants
- Sends presence updates and typing indicators

#### PresenceSimulator (`app/services/presence_simulator.py`)
- Simulates AI clone online/offline status
- Updates presence in database and cache
- Broadcasts presence changes via WebSocket
- Can be triggered manually or scheduled

---

## Message Fetching Optimization

### Telegram/WhatsApp Approach
1. **Pagination**: Load messages in chunks (e.g., 50 at a time)
2. **Incremental loading**: Fetch older messages on scroll
3. **Real-time push**: New messages via WebSocket
4. **Caching**: Recent messages in Redis for fast access

### Our Implementation
```python
# Efficient pagination with composite index
GET /chats/{chat_id}/messages?page=1&page_size=50

# Database query uses index on (chat_id, timestamp)
SELECT * FROM chat_messages 
WHERE chat_id = ? 
ORDER BY timestamp DESC 
LIMIT 50 OFFSET 0
```

**Performance optimizations**:
- Composite index `(chat_id, timestamp)` for fast pagination
- Redis caching for first page (most frequently accessed)
- Async database queries
- Connection pooling (pool_size=10, max_overflow=20)

---

## Presence System

### How It Works

1. **Storage**: 
   - Primary: PostgreSQL `agent_clones` table
   - Cache: Redis with 1-hour TTL

2. **Updates**:
   ```python
   # Manual update via API
   PATCH /agents/clones/{clone_id}/presence
   {"is_online": false}
   
   # Automatic simulation (can be scheduled)
   presence_simulator.toggle_random_clone_presence(db)
   ```

3. **Broadcasting**:
   - Presence change → Update DB and Redis
   - Get all chats where clone participates
   - Broadcast to all users in those chats via WebSocket

4. **Display**:
   - Online: Show green indicator
   - Offline: Show "last seen at 2:30 PM"

---

## AI Response Logic

### When User Sends Message

1. **Save user message** to database
2. **Broadcast** to WebSocket clients
3. **Background task** generates AI responses:
   - Find all AI clone participants in chat
   - For each clone:
     - Check if `is_online == true`
     - If offline: Skip or send offline message
     - If online: Generate AI response using clone's personality
     - Save AI message to database
     - Broadcast to WebSocket clients

### Offline Behavior

```python
if clone.is_online:
    # Generate and send response
    response = await ai_agent.generate_response(...)
else:
    if clone.auto_respond_when_offline:
        # Send offline message
        response = clone.offline_message or "I'm currently offline"
    else:
        # Don't respond
        return
```

---

## Optimizations and Best Practices

### Database
- ✅ Composite indexes for common queries
- ✅ Connection pooling (10 connections, 20 overflow)
- ✅ Async queries with SQLAlchemy 2.0
- ✅ Proper foreign keys and cascades
- ✅ Check constraints for data validation

### Caching
- ✅ Redis for presence (1-hour TTL)
- ✅ Redis for recent messages (5-minute TTL)
- ✅ Graceful degradation if Redis unavailable

### Real-time
- ✅ WebSocket connection management
- ✅ Chat room subscriptions
- ✅ Efficient broadcasting (only to subscribed users)

### Security
- ✅ JWT authentication for all endpoints
- ✅ WebSocket authentication via token
- ✅ User authorization (verify chat participation)
- ✅ Input validation with Pydantic

### Scalability
- ✅ Pagination for all list endpoints
- ✅ Background tasks for AI responses
- ✅ Indexed queries to avoid N+1 problems
- ✅ Async/await throughout

---

## Testing Instructions

### 1. Install Dependencies

```bash
cd /home/mcjohn/Projects/starter/backend
pip install -r requirements.txt
```

### 2. Configure Environment

Create `.env` file:
```env
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/dbname
SECRET_KEY=your-secret-key-change-in-production
REDIS_URL=redis://localhost:6379/0  # Optional
```

### 3. Run Migrations

```bash
# Apply migrations
alembic upgrade head
```

### 4. Start Backend

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 5. Test API Flow

**Step 1: Register and Login**
```bash
# Register
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"password123","age":25}'

# Login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"password123"}'
# Save the token
```

**Step 2: Create Base Agent**
```bash
curl -X POST http://localhost:8000/api/v1/agents \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Friendly Assistant",
    "description": "A helpful AI assistant",
    "personality_archetype": "friendly",
    "affection_level": 0.7,
    "playfulness": 0.6
  }'
# Note the agent_id
```

**Step 3: Create Agent Clones**
```bash
curl -X POST http://localhost:8000/api/v1/agents/1/clones \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "clone_name": "Assistant Clone 1",
    "personality_variation": "More formal and professional",
    "affection_modifier": -0.2
  }'
# Note the clone_id
```

**Step 4: Create Chat**
```bash
curl -X POST http://localhost:8000/api/v1/chats \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "chat_type": "direct",
    "participant_clone_ids": [1]
  }'
# Note the chat_id
```

**Step 5: Send Message**
```bash
curl -X POST http://localhost:8000/api/v1/chats/1/messages \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"content": "Hello, how are you?"}'
# AI clone will respond in background
```

**Step 6: Get Messages**
```bash
curl http://localhost:8000/api/v1/chats/1/messages?page=1&page_size=50 \
  -H "Authorization: Bearer <TOKEN>"
```

**Step 7: Update Clone Presence**
```bash
# Set offline
curl -X PATCH http://localhost:8000/api/v1/agents/clones/1/presence \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"is_online": false}'

# Set online
curl -X PATCH http://localhost:8000/api/v1/agents/clones/1/presence \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"is_online": true}'
```

### 6. Test WebSocket

See the React example in `REACT_EXAMPLE.md` for WebSocket testing.

---

## Deployment Considerations

### Database
- Use Neon serverless PostgreSQL for auto-scaling
- Enable connection pooling
- Set up read replicas for heavy read workloads

### Redis
- Use Redis Cloud or AWS ElastiCache
- Configure persistence for critical data
- Set appropriate TTLs for cache entries

### Backend
- Deploy on serverless (AWS Lambda, Google Cloud Run)
- Use horizontal scaling for WebSocket servers
- Implement rate limiting (already included with slowapi)

### Monitoring
- Track WebSocket connection counts
- Monitor database query performance
- Set up alerts for presence update failures
- Log AI response generation times

---

## Future Enhancements

1. **Message Encryption**: End-to-end encryption for messages
2. **File Attachments**: Support for images, videos, documents
3. **Voice Messages**: Audio message support
4. **Read Receipts**: Track message read status
5. **Push Notifications**: Mobile push for offline users
6. **Message Search**: Full-text search across messages
7. **User Blocking**: Block specific users or clones
8. **Chat Archives**: Archive old chats
9. **Message Reactions**: Emoji reactions to messages
10. **Scheduled Messages**: Send messages at specific times

---

## API Documentation

Once running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## Support

For issues or questions, check the logs:
```bash
# Backend logs show all operations
tail -f logs/app.log
```

Common issues:
- **WebSocket connection fails**: Check JWT token validity
- **AI not responding**: Verify clone is online (`is_online=true`)
- **Slow message fetching**: Check database indexes are created
- **Redis errors**: Redis is optional, app works without it
