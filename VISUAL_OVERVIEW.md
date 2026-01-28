# 🎨 Visual System Overview

## System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           CLIENT APPLICATIONS                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                               │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐                  │
│  │  Web Client  │    │ Mobile App   │    │  Desktop App │                  │
│  │  (React)     │    │  (Future)    │    │  (Future)    │                  │
│  └──────┬───────┘    └──────┬───────┘    └──────┬───────┘                  │
│         │                   │                    │                           │
│         └───────────────────┴────────────────────┘                           │
│                             │                                                │
│                    REST API + WebSocket                                      │
│                             │                                                │
└─────────────────────────────┼────────────────────────────────────────────────┘
                              │
                    ┌─────────┴─────────┐
                    │                   │
                    ▼                   ▼
        ┌──────────────────┐ ┌──────────────────┐
        │   HTTP/REST      │ │   WebSocket      │
        │   (Port 8000)    │ │   (Port 8000)    │
        └────────┬─────────┘ └────────┬─────────┘
                 │                    │
┌────────────────┴────────────────────┴─────────────────────────────────────┐
│                         LOAD BALANCER (Nginx)                              │
│                         - Round Robin / Least Conn                         │
│                         - WebSocket Upgrade Support                        │
│                         - SSL/TLS Termination                              │
└────────────────┬────────────────────┬─────────────────────────────────────┘
                 │                    │
     ┌───────────┴────────┬───────────┴───────────┬──────────────┐
     │                    │                       │              │
     ▼                    ▼                       ▼              ▼
┌─────────┐          ┌─────────┐            ┌─────────┐    ┌─────────┐
│ API     │          │ API     │            │ API     │    │ API     │
│Instance │          │Instance │            │Instance │    │Instance │
│   #1    │          │   #2    │            │   #3    │    │   #N    │
│         │          │         │            │         │    │         │
│ ID:api_1│          │ ID:api_2│            │ ID:api_3│    │ ID:api_n│
└────┬────┘          └────┬────┘            └────┬────┘    └────┬────┘
     │                    │                       │              │
     │    ┌───────────────┴───────────────────────┴──────────────┘
     │    │
     │    │  WebSocket Connections Registry (per instance)
     │    │  ├─ user:1 → {ws_conn_1, ws_conn_2}
     │    │  ├─ user:2 → {ws_conn_3}
     │    │  └─ user:N → {ws_conn_N}
     │    │
     └────┼──────────────────────────────────────────────────────┐
          │                                                       │
          ▼                                                       ▼
┌──────────────────────────────────────┐        ┌────────────────────────────┐
│      REDIS PUB/SUB + CACHE           │        │   POSTGRESQL DATABASE      │
├──────────────────────────────────────┤        ├────────────────────────────┤
│                                      │        │                            │
│ Pub/Sub Channels:                    │        │ Tables:                    │
│ ├─ chat:1                            │        │ ├─ users                   │
│ ├─ chat:2                            │        │ ├─ agents                  │
│ ├─ chat:N                            │        │ ├─ user_agents             │
│ ├─ presence                          │        │ ├─ chats                   │
│ ├─ typing:{chat_id}                  │        │ ├─ chat_participants       │
│ └─ receipts:{chat_id}                │        │ ├─ chat_messages           │
│                                      │        │ ├─ message_receipts        │
│ Cache Keys:                          │        │ └─ offline_message_queue   │
│ ├─ presence:agent:{id}               │        │                            │
│ ├─ presence:user:{id}                │        │ Indexes:                   │
│ ├─ messages:chat:{id}:recent         │        │ ├─ idx_messages_chat_time  │
│ ├─ ws:connections:user:{id}          │        │ ├─ idx_receipts_message    │
│ └─ ws:instance:{id}:connections      │        │ ├─ idx_offline_queue_user  │
│                                      │        │ └─ idx_agents_online       │
│ TTL:                                 │        │                            │
│ ├─ Presence: 1 hour                  │        │ Connection Pool:           │
│ ├─ Messages: 5 minutes               │        │ ├─ Min: 5                  │
│ └─ Connections: 24 hours             │        │ ├─ Max: 20                 │
│                                      │        │ └─ Overflow: 10            │
└──────────────────────────────────────┘        └────────────────────────────┘
```

---

## Message Flow Diagram

```
┌─────────┐                                                    ┌─────────┐
│  User   │                                                    │AI Agent │
│ Client  │                                                    │ (Bot)   │
└────┬────┘                                                    └────┬────┘
     │                                                              │
     │ 1. Send Message (HTTP POST)                                 │
     │    POST /api/v1/chats/2/messages                            │
     │    {"content": "Hello @Agent_Alice!"}                       │
     ├──────────────────────────────────────────┐                  │
     │                                           ▼                  │
     │                                    ┌──────────────┐          │
     │                                    │   FastAPI    │          │
     │                                    │  Instance 1  │          │
     │                                    └──────┬───────┘          │
     │                                           │                  │
     │                                           │ 2. Authenticate  │
     │                                           │    Validate      │
     │                                           ▼                  │
     │                                    ┌──────────────┐          │
     │                                    │  PostgreSQL  │          │
     │                                    │  INSERT INTO │          │
     │                                    │chat_messages │          │
     │                                    └──────┬───────┘          │
     │                                           │                  │
     │                                           │ 3. Create        │
     │                                           │    Receipts      │
     │                                           ▼                  │
     │                                    ┌──────────────┐          │
     │                                    │  PostgreSQL  │          │
     │                                    │  INSERT INTO │          │
     │                                    │   receipts   │          │
     │                                    └──────┬───────┘          │
     │                                           │                  │
     │                                           │ 4. Queue for     │
     │                                           │    Offline       │
     │                                           ▼                  │
     │                                    ┌──────────────┐          │
     │                                    │  PostgreSQL  │          │
     │                                    │  INSERT INTO │          │
     │                                    │offline_queue │          │
     │                                    └──────┬───────┘          │
     │                                           │                  │
     │                                           │ 5. Publish to    │
     │                                           │    Redis Pub/Sub │
     │                                           ▼                  │
     │                                    ┌──────────────┐          │
     │                                    │ Redis Pub/Sub│          │
     │                                    │PUBLISH       │          │
     │                                    │chat:2 {...}  │          │
     │                                    └──────┬───────┘          │
     │                                           │                  │
     │                                           │ 6. All instances │
     │                                           │    receive event │
     │        ┌──────────────────────────────────┼──────────────────┤
     │        │              │                   │                  │
     │        ▼              ▼                   ▼                  ▼
     │   ┌────────┐    ┌────────┐          ┌────────┐        ┌────────┐
     │   │Instance│    │Instance│          │Instance│        │Instance│
     │   │   1    │    │   2    │          │   3    │        │   N    │
     │   └───┬────┘    └───┬────┘          └───┬────┘        └───┬────┘
     │       │             │                   │                  │
     │       │ 7. Fan-out to connected WebSocket clients          │
     │       │             │                   │                  │
     │       ▼             ▼                   ▼                  ▼
     │   ┌────────┐    ┌────────┐          ┌────────┐        ┌────────┐
     │   │ User 1 │    │ User 2 │          │ User 3 │        │Agent 1 │
     │   │(online)│    │(online)│          │(online)│        │(online)│
     │   └────────┘    └────────┘          └────────┘        └────────┘
     │                                                              │
     │ 8. Receive Message via WebSocket                            │
     │◄─────────────────────────────────────────────────────────────┤
     │    {"type": "message", "data": {...}}                       │
     │                                                              │
     │                                                              │ 9. AI Agent
     │                                                              │    Processes
     │                                                              ▼
     │                                                       ┌──────────────┐
     │                                                       │  AI Service  │
     │                                                       │  - Context   │
     │                                                       │  - Mentions  │
     │                                                       │  - Generate  │
     │                                                       └──────┬───────┘
     │                                                              │
     │                                                              │ 10. OpenAI
     │                                                              ▼
     │                                                       ┌──────────────┐
     │                                                       │  OpenAI API  │
     │                                                       │  GPT-4       │
     │                                                       └──────┬───────┘
     │                                                              │
     │                                                              │ 11. Save
     │                                                              │     Response
     │                                                              ▼
     │                                                       ┌──────────────┐
     │                                                       │  PostgreSQL  │
     │                                                       │  INSERT INTO │
     │                                                       │   messages   │
     │                                                       └──────┬───────┘
     │                                                              │
     │                                                              │ 12. Publish
     │                                                              ▼
     │                                                       ┌──────────────┐
     │                                                       │ Redis Pub/Sub│
     │                                                       │PUBLISH       │
     │                                                       │chat:2 {...}  │
     │                                                       └──────┬───────┘
     │                                                              │
     │ 13. Receive AI Response                                     │
     │◄─────────────────────────────────────────────────────────────┤
     │    {"type": "message", "sender": "Agent_Alice", ...}        │
     │                                                              │
     ▼                                                              ▼
┌─────────┐                                                    ┌─────────┐
│  User   │                                                    │AI Agent │
│ Sees    │                                                    │Replied  │
│Response │                                                    │         │
└─────────┘                                                    └─────────┘
```

---

## WebSocket Connection Lifecycle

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
     │ 2. Authenticate JWT
     ▼
┌─────────────────┐
│  Decode JWT     │
│  Extract user_id│
└────┬────────────┘
     │
     │ 3. Register Connection
     ▼
┌─────────────────────────────────────┐
│  Enhanced WebSocket Manager         │
│  ├─ active_connections[user_id]     │
│  │   └─ Add WebSocket               │
│  └─ Update Redis:                   │
│      ws:connections:user:{id}       │
└────┬────────────────────────────────┘
     │
     │ 4. Deliver Offline Messages
     ▼
┌─────────────────────────────────────┐
│  Query offline_message_queue        │
│  WHERE user_id = ? AND delivered=0  │
│  ├─ Message 1 (queued 2 hours ago)  │
│  ├─ Message 2 (queued 1 hour ago)   │
│  └─ Message N                        │
└────┬────────────────────────────────┘
     │
     │ 5. Send Offline Messages
     ▼
┌─────────┐
│ Client  │◄─── {"type": "offline_message", "data": {...}}
└────┬────┘
     │
     │ 6. Subscribe to Chat
     │    {"action": "subscribe", "chat_id": 1}
     ▼
┌─────────────────────────────────────┐
│  WebSocket Manager                  │
│  ├─ chat_subscriptions[1]           │
│  │   └─ Add user_id                 │
│  └─ Subscribe to Redis:             │
│      chat:1                          │
└────┬────────────────────────────────┘
     │
     │ 7. Confirmation
     ▼
┌─────────┐
│ Client  │◄─── {"type": "subscribed", "data": {"chat_id": 1}}
└────┬────┘
     │
     │ 8. Heartbeat (every 30s)
     │    {"action": "heartbeat"}
     ▼
┌─────────────────┐
│  Keep-Alive     │
│  Update Redis   │
└────┬────────────┘
     │
     │ 9. Receive Real-Time Events
     ▼
┌─────────┐
│ Client  │◄─── {"type": "message", ...}
│         │◄─── {"type": "typing", ...}
│         │◄─── {"type": "presence", ...}
│         │◄─── {"type": "receipt", ...}
└────┬────┘
     │
     │ 10. Disconnect
     ▼
┌─────────────────────────────────────┐
│  WebSocket Manager                  │
│  ├─ Remove from active_connections  │
│  ├─ Remove from chat_subscriptions  │
│  └─ Update Redis:                   │
│      DELETE ws:connections:user:{id}│
└─────────────────────────────────────┘
```

---

## Database Query Flow

```
┌─────────────────────────────────────────────────────────────┐
│                    GET MESSAGES REQUEST                      │
│         GET /api/v1/chats/1/messages?limit=50&offset=0      │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │ Check Redis     │
                    │ Cache           │
                    └────┬────────────┘
                         │
                    ┌────┴────┐
                    │         │
                    ▼         ▼
                 CACHE      CACHE
                  HIT       MISS
                    │         │
                    │         ▼
                    │    ┌─────────────────────────────────┐
                    │    │ PostgreSQL Query:               │
                    │    │ SELECT * FROM chat_messages     │
                    │    │ WHERE chat_id = 1               │
                    │    │ ORDER BY timestamp DESC         │
                    │    │ LIMIT 50 OFFSET 0               │
                    │    │                                 │
                    │    │ Uses Index:                     │
                    │    │ idx_messages_chat_timestamp     │
                    │    └────┬────────────────────────────┘
                    │         │
                    │         │ Query Time: ~5-10ms
                    │         ▼
                    │    ┌─────────────────┐
                    │    │ Cache Result    │
                    │    │ in Redis        │
                    │    │ TTL: 5 minutes  │
                    │    └────┬────────────┘
                    │         │
                    └────┬────┘
                         │
                         ▼
                    ┌─────────────────┐
                    │ Return to       │
                    │ Client          │
                    │ Response Time:  │
                    │ <50ms (cached)  │
                    │ <100ms (uncached)│
                    └─────────────────┘
```

---

## Horizontal Scaling Architecture

```
                    ┌─────────────────┐
                    │   Internet      │
                    └────────┬────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │  Load Balancer  │
                    │  (Nginx/HAProxy)│
                    │                 │
                    │  Algorithm:     │
                    │  - Least Conn   │
                    │  - Round Robin  │
                    │  - IP Hash      │
                    └────────┬────────┘
                             │
         ┌───────────────────┼───────────────────┐
         │                   │                   │
         ▼                   ▼                   ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│  FastAPI        │ │  FastAPI        │ │  FastAPI        │
│  Instance 1     │ │  Instance 2     │ │  Instance 3     │
│                 │ │                 │ │                 │
│  ID: api_1      │ │  ID: api_2      │ │  ID: api_3      │
│  Port: 8000     │ │  Port: 8000     │ │  Port: 8000     │
│                 │ │                 │ │                 │
│  WS Conns:      │ │  WS Conns:      │ │  WS Conns:      │
│  - User 1       │ │  - User 2       │ │  - User 3       │
│  - User 4       │ │  - User 5       │ │  - User 6       │
└────┬────────────┘ └────┬────────────┘ └────┬────────────┘
     │                   │                   │
     │                   │                   │
     └───────────────────┼───────────────────┘
                         │
         ┌───────────────┴───────────────┐
         │                               │
         ▼                               ▼
┌──────────────────────┐      ┌──────────────────────┐
│  Redis Pub/Sub       │      │  PostgreSQL          │
│                      │      │  (Neon)              │
│  Channels:           │      │                      │
│  - chat:*            │      │  All instances       │
│  - presence          │      │  share same DB       │
│  - typing:*          │      │                      │
│                      │      │  Connection Pool:    │
│  All instances       │      │  - Per instance: 20  │
│  subscribe to        │      │  - Total: 60         │
│  same channels       │      │                      │
└──────────────────────┘      └──────────────────────┘

Message Flow:
1. User 1 (on Instance 1) sends message
2. Instance 1 saves to PostgreSQL
3. Instance 1 publishes to Redis: chat:1
4. All instances receive event
5. Instance 1 delivers to User 1, User 4
6. Instance 2 delivers to User 2, User 5
7. Instance 3 delivers to User 3, User 6
```

---

## Data Model Relationships

```
┌──────────────┐
│    users     │
│──────────────│
│ id (PK)      │
│ username     │
│ email        │
│ password     │
└──────┬───────┘
       │ 1
       │
       │ N
       ▼
┌──────────────┐         N ┌──────────────┐
│ user_agents  │◄──────────┤   agents     │
│──────────────│           │──────────────│
│ id (PK)      │           │ id (PK)      │
│ user_id (FK) │           │ name         │
│ agent_id (FK)│           │ personality  │
└──────────────┘           │ is_online    │
                           │ last_seen    │
                           └──────┬───────┘
                                  │ N
                                  │
                                  │ 1
       ┌──────────────────────────┘
       │
       ▼
┌──────────────────┐
│chat_participants │
│──────────────────│
│ id (PK)          │
│ chat_id (FK)     │
│ agent_id (FK)    │
│ role             │
└────────┬─────────┘
         │ N
         │
         │ 1
         ▼
    ┌─────────┐
    │  chats  │
    │─────────│
    │ id (PK) │
    │ user_id │
    │ type    │
    │ title   │
    └────┬────┘
         │ 1
         │
         │ N
         ▼
┌──────────────────┐
│  chat_messages   │
│──────────────────│
│ id (PK)          │
│ chat_id (FK)     │
│ sender_type      │
│ sender_agent_id  │
│ content          │
│ timestamp        │
│ reply_to_id (FK) │
└────┬─────────────┘
     │ 1
     │
     ├─────────────┐
     │ N           │ N
     ▼             ▼
┌──────────────┐ ┌──────────────────────┐
│message_      │ │offline_message_queue │
│receipts      │ │──────────────────────│
│──────────────│ │ id (PK)              │
│ id (PK)      │ │ message_id (FK)      │
│ message_id   │ │ user_id (FK)         │
│ user_id (FK) │ │ agent_id (FK)        │
│ agent_id (FK)│ │ delivered            │
│ delivered_at │ │ priority             │
│ read_at      │ └──────────────────────┘
└──────────────┘
```

---

**This visual overview helps understand the complete system architecture!** 🎨
