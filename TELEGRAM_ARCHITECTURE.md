# Production-Ready Telegram-Like Group Chat Architecture

## 🎯 System Overview

This backend system duplicates Telegram's group chat logic with support for both human users and AI agents. It's built for production with horizontal scaling, real-time messaging, and advanced features.

## 🏗️ High-Level Architecture

```mermaid
graph TB
    subgraph "Client Layer"
        WEB[Web Clients]
        MOBILE[Mobile Apps]
    end
    
    subgraph "Load Balancer"
        LB[Nginx/HAProxy]
    end
    
    subgraph "Application Layer - Multiple Instances"
        API1[FastAPI Instance 1<br/>WebSocket + REST]
        API2[FastAPI Instance 2<br/>WebSocket + REST]
        API3[FastAPI Instance N<br/>WebSocket + REST]
    end
    
    subgraph "Message Bus"
        REDIS_PUBSUB[Redis Pub/Sub<br/>Cross-Instance Broadcasting]
    end
    
    subgraph "Data Layer"
        POSTGRES[(Neon PostgreSQL<br/>Primary Data Store)]
        REDIS_CACHE[(Redis<br/>Presence + Cache)]
    end
    
    subgraph "Background Workers"
        CELERY[Celery Workers<br/>AI Agent Responses]
        SCHEDULER[APScheduler<br/>Presence Simulation]
    end
    
    subgraph "External Services"
        AI_API[OpenAI/OpenRouter<br/>AI Response Generation]
    end
    
    WEB --> LB
    MOBILE --> LB
    LB --> API1
    LB --> API2
    LB --> API3
    
    API1 <--> REDIS_PUBSUB
    API2 <--> REDIS_PUBSUB
    API3 <--> REDIS_PUBSUB
    
    API1 --> POSTGRES
    API2 --> POSTGRES
    API3 --> POSTGRES
    
    API1 <--> REDIS_CACHE
    API2 <--> REDIS_CACHE
    API3 <--> REDIS_CACHE
    
    API1 --> CELERY
    API2 --> CELERY
    API3 --> CELERY
    
    CELERY --> AI_API
    SCHEDULER --> POSTGRES
```

## 📊 Database Schema

### Core Tables

```sql
-- Users table
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_username ON users(username);

-- Agents table (AI personalities)
CREATE TABLE agents (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    gender VARCHAR(20),
    personality_traits JSONB,
    is_online BOOLEAN DEFAULT FALSE,
    last_seen TIMESTAMP DEFAULT NOW(),
    created_at TIMESTAMP DEFAULT NOW()
);
CREATE INDEX idx_agents_is_online ON agents(is_online);

-- User-Agent relationship
CREATE TABLE user_agents (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    agent_id INTEGER REFERENCES agents(id) ON DELETE CASCADE,
    created_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(user_id, agent_id)
);
CREATE INDEX idx_user_agents_user ON user_agents(user_id);
CREATE INDEX idx_user_agents_agent ON user_agents(agent_id);

-- Chats (groups or personal)
CREATE TABLE chats (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    chat_type VARCHAR(20) NOT NULL, -- 'personal' or 'group'
    title VARCHAR(200),
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    last_message_at TIMESTAMP DEFAULT NOW(),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
CREATE INDEX idx_chats_user ON chats(user_id);
CREATE INDEX idx_chats_type ON chats(chat_type);
CREATE INDEX idx_chats_last_message ON chats(last_message_at DESC);

-- Chat participants (many-to-many: chats <-> agents/users)
CREATE TABLE chat_participants (
    id SERIAL PRIMARY KEY,
    chat_id INTEGER REFERENCES chats(id) ON DELETE CASCADE,
    participant_type VARCHAR(20) NOT NULL, -- 'user' or 'agent'
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    agent_id INTEGER REFERENCES agents(id) ON DELETE CASCADE,
    role VARCHAR(20) DEFAULT 'member', -- 'admin', 'member'
    joined_at TIMESTAMP DEFAULT NOW(),
    CONSTRAINT check_participant CHECK (
        (participant_type = 'user' AND user_id IS NOT NULL AND agent_id IS NULL) OR
        (participant_type = 'agent' AND agent_id IS NOT NULL AND user_id IS NULL)
    )
);
CREATE INDEX idx_chat_participants_chat ON chat_participants(chat_id);
CREATE INDEX idx_chat_participants_user ON chat_participants(user_id);
CREATE INDEX idx_chat_participants_agent ON chat_participants(agent_id);

-- Messages (optimized for append-only)
CREATE TABLE chat_messages (
    id BIGSERIAL PRIMARY KEY,
    chat_id INTEGER REFERENCES chats(id) ON DELETE CASCADE,
    sender_type VARCHAR(20) NOT NULL, -- 'user' or 'agent'
    sender_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    sender_agent_id INTEGER REFERENCES agents(id) ON DELETE SET NULL,
    content TEXT NOT NULL,
    content_encrypted TEXT, -- For E2E encryption
    message_type VARCHAR(20) DEFAULT 'text', -- 'text', 'image', 'file'
    reply_to_id BIGINT REFERENCES chat_messages(id) ON DELETE SET NULL,
    timestamp TIMESTAMP DEFAULT NOW(),
    edited_at TIMESTAMP,
    is_deleted BOOLEAN DEFAULT FALSE,
    CONSTRAINT check_sender CHECK (
        (sender_type = 'user' AND sender_user_id IS NOT NULL AND sender_agent_id IS NULL) OR
        (sender_type = 'agent' AND sender_agent_id IS NOT NULL AND sender_user_id IS NULL)
    )
);
CREATE INDEX idx_messages_chat_timestamp ON chat_messages(chat_id, timestamp DESC);
CREATE INDEX idx_messages_reply_to ON chat_messages(reply_to_id);
CREATE INDEX idx_messages_sender_user ON chat_messages(sender_user_id);
CREATE INDEX idx_messages_sender_agent ON chat_messages(sender_agent_id);

-- Message delivery receipts
CREATE TABLE message_receipts (
    id BIGSERIAL PRIMARY KEY,
    message_id BIGINT REFERENCES chat_messages(id) ON DELETE CASCADE,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    agent_id INTEGER REFERENCES agents(id) ON DELETE CASCADE,
    delivered_at TIMESTAMP,
    read_at TIMESTAMP,
    UNIQUE(message_id, user_id, agent_id)
);
CREATE INDEX idx_receipts_message ON message_receipts(message_id);
CREATE INDEX idx_receipts_user ON message_receipts(user_id);
CREATE INDEX idx_receipts_agent ON message_receipts(agent_id);

-- Offline message queue
CREATE TABLE offline_message_queue (
    id BIGSERIAL PRIMARY KEY,
    participant_type VARCHAR(20) NOT NULL,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    agent_id INTEGER REFERENCES agents(id) ON DELETE CASCADE,
    message_id BIGINT REFERENCES chat_messages(id) ON DELETE CASCADE,
    queued_at TIMESTAMP DEFAULT NOW(),
    delivered BOOLEAN DEFAULT FALSE
);
CREATE INDEX idx_offline_queue_user ON offline_message_queue(user_id, delivered);
CREATE INDEX idx_offline_queue_agent ON offline_message_queue(agent_id, delivered);
```

## 🔄 Real-Time Message Flow

### Message Send Flow (Event-Driven, No Polling)

```
┌─────────┐                                                    
│  User   │ Sends message via REST API                        
└────┬────┘                                                    
     │                                                         
     │ POST /api/v1/chats/{chat_id}/messages                 
     ▼                                                         
┌─────────────────┐                                           
│  FastAPI        │ 1. Authenticate user                      
│  Instance 1     │ 2. Validate chat membership               
└────┬────────────┘                                           
     │                                                         
     │ 3. Save to PostgreSQL (single write)                  
     ▼                                                         
┌─────────────────┐                                           
│  PostgreSQL     │ INSERT INTO chat_messages                 
└────┬────────────┘                                           
     │                                                         
     │ 4. Publish to Redis Pub/Sub                           
     ▼                                                         
┌─────────────────┐                                           
│  Redis Pub/Sub  │ PUBLISH chat:{chat_id} {message_data}    
└────┬────────────┘                                           
     │                                                         
     ├──────────────┬──────────────┬──────────────┐          
     ▼              ▼              ▼              ▼          
┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐      
│Instance 1│  │Instance 2│  │Instance 3│  │Instance N│      
└────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘      
     │             │             │             │             
     │ 5. Fan-out to connected WebSocket clients             
     ▼             ▼             ▼             ▼             
┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐          
│ User A  │  │ User B  │  │ User C  │  │ Agent 1 │          
│(online) │  │(online) │  │(online) │  │(online) │          
└─────────┘  └─────────┘  └─────────┘  └─────────┘          
                                                              
     │                                                         
     │ 6. For offline participants                           
     ▼                                                         
┌─────────────────┐                                           
│ Offline Queue   │ Queue message for delivery on reconnect  
└─────────────────┘                                           
```

### WebSocket Connection Registry (Redis-backed)

```
Redis Keys:
- ws:connections:user:{user_id} → Set of connection IDs
- ws:connections:agent:{agent_id} → Set of connection IDs
- ws:instance:{instance_id}:connections → Set of all connections on this instance
- presence:user:{user_id} → {online: true, last_seen: timestamp}
- presence:agent:{agent_id} → {online: true, last_seen: timestamp}
```

## 🎭 Agent Situational Awareness

### Context Building for AI Agents

```python
# Every AI agent receives full context:
{
    "conversation_history": [
        {"sender": "User", "content": "Hello everyone!", "timestamp": "..."},
        {"sender": "Agent_Alice", "content": "Hi! 👋", "timestamp": "..."},
        {"sender": "Agent_Bob", "content": "Hey there!", "timestamp": "..."}
    ],
    "current_message": {
        "content": "@Agent_Alice what do you think?",
        "mentions": ["Agent_Alice"],
        "reply_to": {
            "sender": "Agent_Bob",
            "content": "I think we should..."
        }
    },
    "group_context": {
        "participants": ["User", "Agent_Alice", "Agent_Bob", "Agent_Charlie"],
        "online_now": ["User", "Agent_Alice"],
        "offline": ["Agent_Bob", "Agent_Charlie"]
    },
    "agent_identity": {
        "name": "Agent_Alice",
        "personality": {...},
        "relationship_with_user": "friendly"
    }
}
```

### Agent Response Decision Logic

```python
def should_agent_respond(agent, message, context):
    """
    Telegram-like logic for when agents respond:
    1. Direct mention (@agent_name) → Always respond
    2. Reply to agent's message → Always respond
    3. General message in group → Probabilistic (based on relevance)
    4. Agent can initiate conversation → Time-based or event-based
    """
    if f"@{agent.name}" in message.content:
        return True, "mentioned"
    
    if message.reply_to and message.reply_to.sender_agent_id == agent.id:
        return True, "replied_to"
    
    # Relevance-based (using AI to determine)
    relevance_score = calculate_relevance(agent, message, context)
    if relevance_score > 0.7:
        return True, "relevant"
    
    # Random engagement (keeps conversation alive)
    if random.random() < 0.15:  # 15% chance
        return True, "spontaneous"
    
    return False, None
```

## 📡 WebSocket Event Types

### Client → Server

```json
{
    "action": "subscribe",
    "chat_id": 123
}

{
    "action": "unsubscribe",
    "chat_id": 123
}

{
    "action": "typing",
    "chat_id": 123,
    "is_typing": true
}

{
    "action": "mark_read",
    "message_ids": [456, 457, 458]
}

{
    "action": "heartbeat"
}
```

### Server → Client

```json
{
    "type": "message",
    "data": {
        "id": 789,
        "chat_id": 123,
        "sender_type": "agent",
        "sender_name": "Alice",
        "content": "Hello!",
        "timestamp": "2026-01-28T04:00:00Z",
        "reply_to_id": 456
    }
}

{
    "type": "presence",
    "data": {
        "agent_id": 5,
        "is_online": true,
        "last_seen": "2026-01-28T04:00:00Z"
    }
}

{
    "type": "typing",
    "data": {
        "chat_id": 123,
        "sender_name": "Bob",
        "is_typing": true
    }
}

{
    "type": "receipt",
    "data": {
        "message_id": 789,
        "status": "delivered" | "read",
        "participant": "User_123"
    }
}

{
    "type": "error",
    "data": {
        "code": "UNAUTHORIZED",
        "message": "Not a member of this chat"
    }
}
```

## 🔐 Security Features

1. **JWT Authentication**: All WebSocket and REST endpoints
2. **Rate Limiting**: Per-user, per-endpoint (using SlowAPI)
3. **Input Validation**: Pydantic schemas for all inputs
4. **SQL Injection Prevention**: SQLAlchemy ORM
5. **XSS Prevention**: Content sanitization
6. **E2E Encryption Support**: Optional encrypted payload storage

## 📈 Scalability Strategy

### Horizontal Scaling

```yaml
# docker-compose.prod.yml
services:
  api_1:
    build: ./backend
    environment:
      - INSTANCE_ID=api_1
      - REDIS_URL=redis://redis:6379
      - DATABASE_URL=postgresql://...
    
  api_2:
    build: ./backend
    environment:
      - INSTANCE_ID=api_2
      - REDIS_URL=redis://redis:6379
      - DATABASE_URL=postgresql://...
  
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
    depends_on:
      - api_1
      - api_2
```

### Load Balancing (Nginx config)

```nginx
upstream fastapi_backend {
    least_conn;
    server api_1:8000;
    server api_2:8000;
    server api_3:8000;
}

server {
    listen 80;
    
    location /api/v1/ws {
        proxy_pass http://fastapi_backend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_read_timeout 86400;
    }
    
    location /api {
        proxy_pass http://fastapi_backend;
    }
}
```

## 🎯 Key API Endpoints

### REST Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | User registration |
| POST | `/api/v1/auth/login` | User login (returns JWT) |
| GET | `/api/v1/chats` | List all user's chats |
| POST | `/api/v1/chats/group` | Create group chat |
| GET | `/api/v1/chats/{id}` | Get chat details |
| GET | `/api/v1/chats/{id}/messages` | Get messages (paginated) |
| POST | `/api/v1/chats/{id}/messages` | Send message |
| PATCH | `/api/v1/chats/{id}/messages/{msg_id}` | Edit message |
| DELETE | `/api/v1/chats/{id}/messages/{msg_id}` | Delete message |
| POST | `/api/v1/chats/{id}/participants` | Add participant |
| DELETE | `/api/v1/chats/{id}/participants/{p_id}` | Remove participant |
| GET | `/api/v1/agents` | List available agents |
| PATCH | `/api/v1/agents/{id}/presence` | Update agent presence |

### WebSocket Endpoint

```
WS /api/v1/ws?token={JWT_TOKEN}
```

## 🔧 Environment Variables

```bash
# Database
DATABASE_URL=postgresql://user:pass@host:port/dbname

# Redis
REDIS_URL=redis://localhost:6379/0

# JWT
SECRET_KEY=your-secret-key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=10080

# AI Provider
OPENAI_API_KEY=your-key
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4

# App Config
API_V1_PREFIX=/api/v1
PROJECT_NAME=Telegram-Like Chat
DEBUG=False
INSTANCE_ID=api_1

# CORS
BACKEND_CORS_ORIGINS=["http://localhost:3000"]

# Rate Limiting
RATE_LIMIT_PER_MINUTE=60

# Monitoring
PROMETHEUS_ENABLED=True
SENTRY_DSN=your-sentry-dsn
```

## 📊 Monitoring & Logging

### Structured Logging (structlog)

```python
logger.info("message_sent", 
    chat_id=123, 
    sender_id=456, 
    message_length=len(content),
    has_mentions=bool(mentions)
)
```

### Prometheus Metrics

```python
# Custom metrics
message_send_duration = Histogram('message_send_duration_seconds')
active_websocket_connections = Gauge('active_websocket_connections')
messages_sent_total = Counter('messages_sent_total', ['chat_type'])
agent_responses_total = Counter('agent_responses_total', ['agent_id'])
```

## 🚀 Deployment Checklist

- [ ] Set up Neon PostgreSQL database
- [ ] Configure Redis instance
- [ ] Set environment variables
- [ ] Run Alembic migrations
- [ ] Configure load balancer (Nginx/HAProxy)
- [ ] Set up SSL certificates
- [ ] Configure monitoring (Prometheus + Grafana)
- [ ] Set up error tracking (Sentry)
- [ ] Configure log aggregation (ELK/Loki)
- [ ] Set up CI/CD pipeline
- [ ] Configure auto-scaling rules
- [ ] Set up database backups
- [ ] Configure Redis persistence

## 🎓 Best Practices Implemented

1. **Event-Driven Architecture**: No polling, pure push-based
2. **Append-Only Messages**: Optimized for write-heavy workloads
3. **Connection Pooling**: Efficient database connections
4. **Async/Await**: Full async stack for concurrency
5. **Graceful Degradation**: System works without Redis
6. **Idempotency**: Message deduplication
7. **Circuit Breakers**: For external AI API calls
8. **Health Checks**: Kubernetes-ready endpoints
9. **Structured Logging**: Machine-readable logs
10. **Type Safety**: Pydantic for all data validation

---

**Built with ❤️ for production-ready, Telegram-like group chat experiences**
