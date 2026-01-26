# System Architecture Diagram

## Overall System Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         CLIENT LAYER                                 │
├─────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  ┌──────────────┐        ┌──────────────┐       ┌──────────────┐   │
│  │   Browser    │        │  Mobile App  │       │  React Test  │   │
│  │   (Future)   │        │   (Future)   │       │  Component   │   │
│  └──────┬───────┘        └──────┬───────┘       └──────┬───────┘   │
│         │                       │                       │            │
│         └───────────────────────┴───────────────────────┘            │
│                                 │                                    │
└─────────────────────────────────┼────────────────────────────────────┘
                                  │
                    ┌─────────────┴─────────────┐
                    │                           │
                    ▼                           ▼
        ┌──────────────────┐        ┌──────────────────┐
        │   HTTP/REST API  │        │    WebSocket     │
        │   (Port 8000)    │        │   (Port 8000)    │
        └────────┬─────────┘        └────────┬─────────┘
                 │                           │
┌────────────────┴───────────────────────────┴────────────────────────┐
│                      FASTAPI BACKEND                                 │
├──────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │                    API ENDPOINTS                             │    │
│  ├──────────────┬──────────────┬──────────────┬────────────────┤    │
│  │ /auth/*      │ /agents/*    │ /chats/*     │ /ws            │    │
│  │ Register     │ CRUD Agents  │ CRUD Chats   │ Real-time      │    │
│  │ Login        │ CRUD Clones  │ Messages     │ Updates        │    │
│  │ JWT Tokens   │ Presence     │ Pagination   │ Presence       │    │
│  └──────┬───────┴──────┬───────┴──────┬───────┴────────┬───────┘    │
│         │              │              │                │             │
│  ┌──────▼──────────────▼──────────────▼────────────────▼───────┐    │
│  │                    SERVICES LAYER                            │    │
│  ├──────────────┬──────────────┬──────────────┬────────────────┤    │
│  │ AI Agent     │ WebSocket    │ Presence     │ Redis          │    │
│  │ Response     │ Manager      │ Simulator    │ Service        │    │
│  │ Generator    │ Broadcasting │ Online/      │ Caching        │    │
│  │              │ Subscriptions│ Offline      │ (Optional)     │    │
│  └──────┬───────┴──────┬───────┴──────┬───────┴────────┬───────┘    │
│         │              │              │                │             │
│  ┌──────▼──────────────▼──────────────▼────────────────▼───────┐    │
│  │                    DATA LAYER                                │    │
│  ├──────────────┬──────────────┬──────────────┬────────────────┤    │
│  │ SQLAlchemy   │ Pydantic     │ Alembic      │ Background     │    │
│  │ ORM Models   │ Schemas      │ Migrations   │ Tasks          │    │
│  └──────┬───────┴──────────────┴──────────────┴────────────────┘    │
│         │                                                             │
└─────────┼─────────────────────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      PERSISTENCE LAYER                               │
├─────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  ┌──────────────────────┐              ┌──────────────────────┐     │
│  │   PostgreSQL DB      │              │   Redis Cache        │     │
│  │   (Primary Store)    │              │   (Optional)         │     │
│  ├──────────────────────┤              ├──────────────────────┤     │
│  │ • users              │              │ • presence:clone:*   │     │
│  │ • agents             │              │ • messages:chat:*    │     │
│  │ • agent_clones       │              │ • connections:user:* │     │
│  │ • chats              │              │                      │     │
│  │ • chat_participants  │              │ TTL: 1h - 24h        │     │
│  │ • chat_messages      │              │                      │     │
│  │ • ai_profiles        │              └──────────────────────┘     │
│  │ • user_memory        │                                            │
│  │ • messages (legacy)  │                                            │
│  └──────────────────────┘                                            │
│                                                                       │
└───────────────────────────────────────────────────────────────────────┘
```

---

## Message Flow Diagram

```
┌─────────┐                                                    ┌─────────┐
│  User   │                                                    │AI Clone │
│ Client  │                                                    │ (Bot)   │
└────┬────┘                                                    └────┬────┘
     │                                                              │
     │ 1. Send Message (HTTP POST)                                 │
     ├──────────────────────────────────────────┐                  │
     │                                           ▼                  │
     │                                    ┌──────────────┐          │
     │                                    │   FastAPI    │          │
     │                                    │   Endpoint   │          │
     │                                    └──────┬───────┘          │
     │                                           │                  │
     │                                           │ 2. Save to DB    │
     │                                           ▼                  │
     │                                    ┌──────────────┐          │
     │                                    │  PostgreSQL  │          │
     │                                    └──────┬───────┘          │
     │                                           │                  │
     │ 3. Broadcast via WebSocket                │                  │
     │◄──────────────────────────────────────────┤                  │
     │                                           │                  │
     │                                           │ 4. Trigger AI    │
     │                                           │    Response      │
     │                                           │    (Background)  │
     │                                           ▼                  │
     │                                    ┌──────────────┐          │
     │                                    │  AI Agent    │          │
     │                                    │  Service     │          │
     │                                    └──────┬───────┘          │
     │                                           │                  │
     │                                           │ 5. Check if      │
     │                                           │    Clone Online  │
     │                                           ▼                  │
     │                                    ┌──────────────┐          │
     │                                    │Redis/DB      │          │
     │                                    │is_online=?   │          │
     │                                    └──────┬───────┘          │
     │                                           │                  │
     │                                           │ 6. Generate      │
     │                                           │    Response      │
     │                                           ▼                  │
     │                                    ┌──────────────┐          │
     │                                    │  Grok API    │          │
     │                                    └──────┬───────┘          │
     │                                           │                  │
     │                                           │ 7. Save AI Msg   │
     │                                           ▼                  │
     │                                    ┌──────────────┐          │
     │                                    │  PostgreSQL  │          │
     │                                    └──────┬───────┘          │
     │                                           │                  │
     │ 8. Broadcast AI Response                  │                  │
     │◄──────────────────────────────────────────┤                  │
     │                                           │                  │
     ▼                                           ▼                  ▼
┌─────────┐                                                    ┌─────────┐
│  User   │                                                    │AI Clone │
│ Sees    │                                                    │Responded│
│Response │                                                    │         │
└─────────┘                                                    └─────────┘
```

---

## Presence Update Flow

```
┌──────────┐
│  Admin   │ (or Scheduled Task)
└────┬─────┘
     │
     │ 1. Update Presence (HTTP PATCH)
     │    /agents/clones/{id}/presence
     │    {"is_online": false}
     ▼
┌─────────────────┐
│  FastAPI        │
│  Endpoint       │
└────┬────────────┘
     │
     │ 2. Update Database
     ▼
┌─────────────────┐
│  PostgreSQL     │
│  agent_clones   │
│  is_online=false│
│  last_seen=now  │
└────┬────────────┘
     │
     │ 3. Update Cache
     ▼
┌─────────────────┐
│  Redis          │
│  presence:      │
│  clone:1        │
└────┬────────────┘
     │
     │ 4. Get Affected Chats
     ▼
┌─────────────────┐
│  Query DB       │
│  chat_          │
│  participants   │
└────┬────────────┘
     │
     │ 5. Broadcast to WebSocket Clients
     ├──────────────┬──────────────┬──────────────┐
     ▼              ▼              ▼              ▼
┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────┐
│ User 1  │   │ User 2  │   │ User 3  │   │ User N  │
│ (Chat A)│   │ (Chat A)│   │ (Chat B)│   │ (Chat B)│
└─────────┘   └─────────┘   └─────────┘   └─────────┘
     │              │              │              │
     ▼              ▼              ▼              ▼
  Shows "Last seen at 2:30 PM" in UI
```

---

## Database Schema Relationships

```
┌──────────────┐
│    users     │
└──────┬───────┘
       │
       │ 1:1
       ├─────────────────┐
       │                 │
       ▼                 ▼
┌──────────────┐  ┌──────────────┐
│ ai_profiles  │  │ user_memory  │
└──────────────┘  └──────────────┘
       │
       │ 1:N
       ▼
┌──────────────────┐
│ chat_participants│◄──────────┐
└────────┬─────────┘           │
         │                     │
         │ N:1                 │ N:1
         ▼                     │
    ┌─────────┐                │
    │  chats  │                │
    └────┬────┘                │
         │                     │
         │ 1:N                 │
         ▼                     │
┌──────────────────┐           │
│  chat_messages   │           │
└──────────────────┘           │
                               │
┌──────────────┐               │
│   agents     │               │
└──────┬───────┘               │
       │                       │
       │ 1:N                   │
       ▼                       │
┌──────────────────┐           │
│  agent_clones    │───────────┘
│  (with presence) │
└──────────────────┘
```

---

## WebSocket Connection Flow

```
┌─────────┐
│ Client  │
└────┬────┘
     │
     │ 1. Connect with JWT
     │    ws://localhost:8000/api/v1/ws?token=JWT_TOKEN
     ▼
┌─────────────────┐
│  WebSocket      │
│  Endpoint       │
└────┬────────────┘
     │
     │ 2. Authenticate
     ▼
┌─────────────────┐
│  Decode JWT     │
│  Get user_id    │
└────┬────────────┘
     │
     │ 3. Register Connection
     ▼
┌─────────────────┐
│  WebSocket      │
│  Manager        │
│  active_        │
│  connections    │
└────┬────────────┘
     │
     │ 4. Send Confirmation
     │    {"type": "connected"}
     ▼
┌─────────┐
│ Client  │
└────┬────┘
     │
     │ 5. Subscribe to Chat
     │    {"action": "subscribe", "chat_id": 1}
     ▼
┌─────────────────┐
│  WebSocket      │
│  Manager        │
│  chat_          │
│  subscriptions  │
└────┬────────────┘
     │
     │ 6. Verify Participant
     ▼
┌─────────────────┐
│  Query DB       │
│  chat_          │
│  participants   │
└────┬────────────┘
     │
     │ 7. Confirm Subscription
     │    {"type": "subscribed"}
     ▼
┌─────────┐
│ Client  │ ◄─── Now receives real-time updates
└─────────┘      for this chat
```

---

## Caching Strategy

```
┌─────────────────────────────────────────────────────────────┐
│                    REQUEST FLOW                              │
└─────────────────────────────────────────────────────────────┘

GET /chats/1/messages?page=1
         │
         ▼
    ┌─────────┐
    │ Check   │
    │ Redis   │
    │ Cache   │
    └────┬────┘
         │
    ┌────┴────┐
    │         │
    ▼         ▼
 CACHE      CACHE
  HIT       MISS
    │         │
    │         ▼
    │    ┌─────────┐
    │    │ Query   │
    │    │ Postgres│
    │    └────┬────┘
    │         │
    │         ▼
    │    ┌─────────┐
    │    │ Cache   │
    │    │ Result  │
    │    │ (5 min) │
    │    └────┬────┘
    │         │
    └────┬────┘
         │
         ▼
    ┌─────────┐
    │ Return  │
    │ to User │
    └─────────┘

┌─────────────────────────────────────────────────────────────┐
│                    CACHE INVALIDATION                        │
└─────────────────────────────────────────────────────────────┘

New Message Sent
         │
         ▼
    ┌─────────┐
    │ Save to │
    │ Postgres│
    └────┬────┘
         │
         ▼
    ┌─────────┐
    │ Delete  │
    │ Redis   │
    │ Cache   │
    └────┬────┘
         │
         ▼
    ┌─────────┐
    │Broadcast│
    │WebSocket│
    └─────────┘
```

---

## Scalability Considerations

```
┌─────────────────────────────────────────────────────────────┐
│                    CURRENT SETUP                             │
│                  (Single Server)                             │
└─────────────────────────────────────────────────────────────┘

┌──────────────┐
│   Clients    │
│   (1-1000)   │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│   FastAPI    │
│   Server     │
│   (1 instance)│
└──────┬───────┘
       │
   ┌───┴───┐
   │       │
   ▼       ▼
┌─────┐ ┌─────┐
│ DB  │ │Redis│
└─────┘ └─────┘

┌─────────────────────────────────────────────────────────────┐
│                    SCALED SETUP                              │
│                  (Production)                                │
└─────────────────────────────────────────────────────────────┘

┌──────────────┐
│   Clients    │
│  (10,000+)   │
└──────┬───────┘
       │
       ▼
┌──────────────┐
│Load Balancer │
└──────┬───────┘
       │
   ┌───┴────────────┬────────────┐
   │                │            │
   ▼                ▼            ▼
┌─────────┐   ┌─────────┐  ┌─────────┐
│FastAPI 1│   │FastAPI 2│  │FastAPI N│
└────┬────┘   └────┬────┘  └────┬────┘
     │             │            │
     └─────────────┴────────────┘
                   │
           ┌───────┴───────┐
           │               │
           ▼               ▼
    ┌───────────┐   ┌───────────┐
    │PostgreSQL │   │   Redis   │
    │  Cluster  │   │  Cluster  │
    └───────────┘   └───────────┘
```

---

## Key Design Patterns Used

1. **Repository Pattern**: Database access abstracted through SQLAlchemy
2. **Service Layer**: Business logic separated from API endpoints
3. **Dependency Injection**: FastAPI's Depends() for clean architecture
4. **Observer Pattern**: WebSocket broadcasting for real-time updates
5. **Strategy Pattern**: Different AI personalities through modifiers
6. **Cache-Aside**: Redis caching with database fallback
7. **Background Tasks**: Async AI response generation
8. **Pagination**: Cursor-based for efficient data retrieval

---

This architecture is designed to be:
- ✅ **Scalable**: Horizontal scaling ready
- ✅ **Maintainable**: Clear separation of concerns
- ✅ **Performant**: Indexed queries and caching
- ✅ **Reliable**: Graceful degradation (Redis optional)
- ✅ **Extensible**: Easy to add new features
