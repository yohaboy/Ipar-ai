# Ipar AI — Backend Architecture & API Reference

> Multi-Agent Conversational Orchestration Platform  
> Built with **FastAPI** · **PostgreSQL** · **Redis** · **WebSockets** · **Grok / OpenAI**

---

## Table of Contents

1. [Overview](#1-overview)
2. [Project Structure](#2-project-structure)
3. [Core Concepts](#3-core-concepts)
   - [Agents](#31-agents)
   - [Chats](#32-chats)
   - [Memory Architecture](#33-memory-architecture)
   - [Identity Evolution](#34-identity-evolution)
4. [Orchestration Architecture](#4-orchestration-architecture)
   - [The Full Message Pipeline](#41-the-full-message-pipeline)
   - [Speaker Selection & Speak Score](#42-speaker-selection--speak-score)
   - [Context Builder](#43-context-builder)
   - [Response Generator](#44-response-generator)
   - [Silence Handling](#45-silence-handling)
5. [Services Layer](#5-services-layer)
6. [Real-Time Layer](#6-real-time-layer)
7. [Database Models](#7-database-models)
8. [API Reference](#8-api-reference)
   - [Authentication](#81-authentication)
   - [Agents](#82-agents)
   - [Chats](#83-chats)
   - [WebSocket](#84-websocket)
9. [Configuration & Environment Variables](#9-configuration--environment-variables)
10. [Getting Started](#10-getting-started)

---

## 1. Overview

Ipar AI is a backend for an AI companion chat platform where users hold conversations with one or more AI agents that behave like real people. The platform supports:

- **1:1 Personal Chats** — A user and a single, persistent AI companion.
- **Group Chats** — A user and multiple AI agents (up to 4) who interact with each other and the user simultaneously.

The system is not a simple chatbot wrapper. It implements a full **Multi-Agent Conversational Orchestration Architecture** that governs:

- **Who speaks** in a group conversation (and when to stay silent)
- **What they remember** across sessions (short-term, medium-term, and long-term memory)
- **How personalities evolve** gradually over time based on conversation topics
- **How context is assembled** so each agent always speaks from its own distinctive perspective

---

## 2. Project Structure

```
backend/
└── app/
    ├── main.py                    # FastAPI app entry point, lifespan hooks
    ├── api/                       # HTTP + WebSocket route handlers
    │   ├── auth.py                # Register, login, /me
    │   ├── agents.py              # Agent listing and presence
    │   ├── chats.py               # Chat CRUD and message sending
    │   ├── user.py                # User profile
    │   └── websocket.py           # Real-time WebSocket endpoint
    ├── core/                      # Cross-cutting concerns
    │   ├── config.py              # All settings, loaded from .env
    │   ├── security.py            # JWT creation/validation, password hashing
    │   ├── logging.py             # Structured JSON logger
    │   ├── exceptions.py          # Custom AppException
    │   └── model_manager.py       # Circuit breaker for LLM calls
    ├── db/                        # Database setup
    │   ├── session.py             # AsyncSession factory
    │   ├── base_class.py          # SQLAlchemy declarative base
    │   └── init_db.py             # Seeds default group agents on startup
    ├── models/                    # SQLAlchemy ORM models
    │   ├── user.py
    │   ├── agent.py               # Agent personality, traits, presence
    │   ├── chat.py                # Chat room (personal or group)
    │   ├── chat_participant.py    # Agent ↔ Chat membership + per-agent state
    │   ├── chat_message.py        # Message records
    │   └── memory.py              # LongTermMemory, EpisodicMemory, PersonalitySnapshot
    ├── schemas/                   # Pydantic request/response models
    │   ├── auth.py                # Register, Login, Token, UserResponse
    │   └── chat.py                # Chat, Agent, Message schemas + WebSocket types
    ├── prompts/                   # All LLM prompt text
    │   ├── categories.py          # Governing prompt + 1:1 personality prompts
    │   └── group.py               # Group rules + 4 agent personality archetypes + seed configs
    ├── providers/                 # LLM provider abstraction
    │   ├── base.py                # BaseLLMProvider ABC
    │   ├── grok_provider.py       # xAI Grok (OpenAI-compatible)
    │   ├── openai_provider.py     # OpenAI
    │   └── __init__.py            # ProviderFactory, get_llm_provider()
    └── services/                  # Business logic layer
        ├── agent_orchestrator.py  # 🧠 Central orchestration engine
        ├── context_builder.py     # Assembles layered LLM prompts
        ├── response_generator.py  # Calls LLM, validates output
        ├── context_service.py     # STM, Collective Context, topic momentum
        ├── identity_evolution.py  # Interest tracking, personality drift
        ├── presence_manager.py    # Agent online/offline state machine
        ├── enhanced_websocket_manager.py  # WS connections + deduplication
        ├── redis_service.py       # Caching (presence, messages)
        └── redis_pubsub.py        # Cross-instance Pub/Sub for horizontal scaling
```

---

## 3. Core Concepts

### 3.1 Agents

An **Agent** is an AI personality stored in the database. There are two kinds:

| Type | `is_group_agent` | `is_personal_agent` | Description |
|---|---|---|---|
| **Template / Group Agent** | `true` | `false` | Seeded at startup. Alex, Sarah, David, Emma. Used for group chats. |
| **Personal Agent** | `false` | `true` | A clone of a template, privately owned by one user. Used for 1:1 chats. |

**On registration**, the system automatically:
1. Creates a personal copy of **all 4 template agents** for the new user.
2. Creates a **1:1 personal chat** with the user's chosen agent.
3. Creates a **default group chat** (`AI Support Circle`) with all 4 personal agent copies.

The 4 default archetypes are:

| Name | Archetype | Personality |
|---|---|---|
| **Alex** | `leader` | Confident, assertive, natural moderator |
| **Sarah** | `emotional` | Highly empathetic, warm, emotionally expressive |
| **David** | `logical` | Rational, analytical, voice of reason |
| **Emma** | `playful` | Humorous, lighthearted, brings energy |

Agents have numeric personality **traits** (0.0–1.0):
- `affection_level`, `playfulness`, `emotional_sensitivity`, `humor_level`, `attachment_level`

These traits **drift gradually** over time based on conversation topics (see Identity Evolution).

---

### 3.2 Chats

A **Chat** is a conversation room. It has:
- `chat_type`: `personal` or `group`
- `user_id`: owner
- `context_state`: a JSON blob that stores the live **Shared Group STM** (short-term memory)
- `last_message_at`: used for sidebar ordering

A **ChatParticipant** links an agent to a chat, and also stores per-agent `context_state` (the agent's private perspective within that chat — their stances, interests, emotional reactions).

---

### 3.3 Memory Architecture

The system uses a **3-tier memory model**:

```
┌──────────────────────────────────────────────────────────────┐
│  TIER 1 — Short-Term Memory (STM)                            │
│  • chat.context_state (JSON)                                 │
│  • Shared across all agents in a group                       │
│  • Current topic, genre, tone, open threads, active facts    │
│  • Updated after every message turn                          │
├──────────────────────────────────────────────────────────────┤
│  TIER 2 — Agent Medium-Term (Personal Perspective)           │
│  • chat_participant.context_state (JSON, per agent)          │
│  • Agent's own stances, reactions, interest signals          │
│  • Tracks what THIS agent has noticed / committed to         │
├──────────────────────────────────────────────────────────────┤
│  TIER 3 — Long-Term Memory (LTM)                             │
│  • LongTermMemory DB table (per agent per user)              │
│  • Persistent facts about the user: preferences, history     │
│  • EpisodicMemory: significant conversation moments          │
│  • PersonalitySnapshot: state of evolving traits over time   │
└──────────────────────────────────────────────────────────────┘
```

Additionally, a **Collective Context** block is generated before each response turn. It merges STM + LTM into a **shared world-state** that every agent in the group receives. This ensures they all have the same canonical understanding of "what's happening right now" while still responding from their own personal perspective.

---

### 3.4 Identity Evolution

Each agent's personality **evolves over time** based on conversation topics, managed by `IdentityEvolutionEngine`.

**How it works:**

1. **Interest Tracking**: Every topic discussed increases an agent's interest weight for that topic (stored as JSON in the agent's medium-term context).
2. **Threshold Detection**: If any interest weight crosses `INTEREST_HIGH_THRESHOLD` (0.75), personality drift is triggered.
3. **Personality Drift**: Specific traits shift by small amounts:

| Event | Trait change |
|---|---|
| Repeated topic / high interest | `emotional_sensitivity += 0.03` |
| Conflict detected | `affection_level -= 0.02` |
| High emotional intensity | `playfulness -= 0.015` |
| Alliance with another agent | `affection_level += 0.01` |

4. **Persistence**: After drift, a `PersonalitySnapshot` is saved to the database.

The evolution is **deliberately slow and subtle** — changes are small and accumulate across many conversations.

---

## 4. Orchestration Architecture

The `AgentOrchestrator` is the central brain of the system. It runs entirely in the background after a user message is saved.

### 4.1 The Full Message Pipeline

```
User sends message
       │
       ▼
POST /chats/{id}/messages
  → Save ChatMessage to DB
  → Broadcast via WebSocket to notify frontend
  → Fire background task: agent_orchestrator.handle_user_message()
       │
       ▼
┌─────────────────────────────────────────────────────────────────┐
│  AgentOrchestrator.handle_user_message()                        │
│                                                                 │
│  1. Fetch chat, participants, recent messages (STM window)      │
│  2. Update Shared Group STM (topic, genre, tone, threads)       │
│  3. Determine responders via Speak Score (§4.2)                 │
│  4. For each selected agent, in order:                          │
│     a. Load LTM, agent medium-term context                      │
│     b. Generate Collective Context (§4.3)                       │
│     c. Build layered prompt via ContextBuilder                  │
│     d. Call LLM via ResponseGenerator (§4.4)                    │
│     e. Run identity evolution for this topic/turn               │
│     f. Save ChatMessage to DB                                   │
│     g. Broadcast via WebSocket                                  │
│     h. Sleep for a human-like delay (3–8 seconds)               │
│  5. Update all agent medium-term contexts                       │
│  6. Check if this was the terminal turn → engagement hook       │
└─────────────────────────────────────────────────────────────────┘
```

---

### 4.2 Speaker Selection & Speak Score

When a user message arrives in a group chat, the orchestrator must decide which agents respond and in what order.

Every online agent receives a **Speak Score** (float) calculated from:

| Factor | Effect |
|---|---|
| Agent directly addressed by name | +0.6 |
| Topic matches agent's high interest | +0.4 |
| Last agent to speak gets suppressed | −0.3 |
| Agent spoke in the previous turn | −0.2 |
| Agent's personality aligns with topic genre | +0.1 to +0.3 |
| Social momentum (agent was involved recently) | +0.1 |

Rules:
- Agents with score below threshold → **silent** (no response this turn)
- Per-turn maximum: **2 agents** respond (`GROUP_MAX_RESPONSES_PER_USER_MESSAGE`)
- After 6 consecutive agent-to-agent messages without user input, chain is **stopped** (`MAX_CONSECUTIVE_AGENT_MESSAGES`)
- The agent with the **highest score** in the last turn receives an **engagement hook** that prompts them to address the user by name

---

### 4.3 Context Builder

The `ContextBuilder` assembles the LLM messages array in strict layer order:

**For Group Chats:**

```
Layer 1: CORE IDENTITY + SPEAKER LOCK
         "You are {name}. Speak ONLY as yourself. Never impersonate others."

Layer 2: GROUP RULES + PERSONALITY ARCHETYPE
         Behavioral constraints + personality-specific guidance (LEADER / EMOTIONAL / LOGICAL / PLAYFUL)

Layer 3: OTHER AGENTS INFO
         Short descriptions of who else is in the group

Layer 4: LONG-TERM USER MEMORY (this agent's perspective)
         Persistent facts about the user from the LTM database

Layer 5: COLLECTIVE CONTEXT  ← Spec §C
         Shared world-state: current topic, facts, threads, this agent's interests

Layer 6: AGENT'S PERSONAL PERSPECTIVE (medium-term)
         Private stances, commitments, emotional reactions

Layer 7: CONVERSATION HISTORY
         Recent messages with timestamps, formatted as [Name at HH:MM]: message
```

**For Personal Chats (1:1)** the structure is similar but simpler — no group rules, no other agents layer.

---

### 4.4 Response Generator

The `ResponseGenerator` sends the assembled prompt to the LLM and validates the response:

**Identity Bleed Detection** — If the response starts with `[Other Agent]:` or contains another agent's name as a dialogue header, the response is rejected and regenerated with a reinforced `SPEAKER LOCK` system message. If bleed persists after retry, a minimal safe response is returned.

**Amnesia Detection** — If the agent claims ignorance of something that is clearly in their context (topic mentioned in STM), the response is regenerated with a `CONTINUITY REINFORCEMENT` message.

**Engagement Hook** — The terminal-turn agent (last speaker in the group turn) may have a follow-up question appended. The hook generator calls the LLM separately with a brief prompt to produce a natural, context-specific question. Generic questions ("how are you?") are filtered out.

**Provider Fallback** — The Grok provider tries models in sequence: `grok-2-1212` → `grok-2-vision-1212` → `grok-beta`.

---

### 4.5 Silence Handling

`handle_silence()` is called externally (e.g., by a timer or background job) when a group chat has been idle.

- Reads `topic_momentum` from the STM — a score based on how active the topic was recently
- If momentum is high enough, the agent most interested in the current topic **initiates conversation**
- The initiating agent creates a new message without any user trigger

---

## 5. Services Layer

| Service | Responsibility |
|---|---|
| `agent_orchestrator.py` | Central pipeline — coordinates all other services for each turn |
| `context_builder.py` | Assembles layered LLM prompt messages arrays |
| `response_generator.py` | LLM calls, identity bleed / amnesia validation, engagement hooks |
| `context_service.py` | STM updates, Collective Context generation, topic momentum |
| `identity_evolution.py` | Interest weight tracking, threshold detection, personality drift |
| `presence_manager.py` | Deterministic agent online/offline state machine (runs every 5 min) |
| `enhanced_websocket_manager.py` | WebSocket connection map, deduplication, typing state transitions |
| `redis_service.py` | Caching for presence and recent messages (optional, degrades gracefully) |
| `redis_pubsub.py` | Cross-instance broadcast for horizontal scaling (optional) |

---

## 6. Real-Time Layer

The system uses a **WebSocket-first** approach for chat delivery.

### Connection Lifecycle

```
Client connects → GET /api/v1/ws?token=<JWT>
    │
    ├─ JWT validated
    ├─ manager.connect(ws, user_id)
    └─ Server sends: { type: "connected", data: { user_id } }

Client sends:  { action: "subscribe", chat_id: 5 }
    │
    ├─ Ownership verified (Chat.user_id == user_id)
    ├─ manager.subscribe_to_chat(user_id, 5)
    └─ Server sends: { type: "subscribed", data: { chat_id: 5 } }

(Chat is active. Messages flow in both directions.)

Client sends:  { action: "typing", chat_id: 5, data: { is_typing: true } }
    └─ Broadcasts to all other subscribers: { type: "typing", data: { ... } }

Client sends:  { action: "ping" }
    └─ Server replies: { type: "pong" }

Client disconnects
    └─ manager.disconnect() — cleans up subscriptions + emits typing-stop if needed
```

### Event Types sent to Client

| `type` | Description |
|---|---|
| `connected` | Sent immediately after WS handshake |
| `subscribed` | Confirms chat subscription |
| `message` | New chat message (from user or agent) |
| `typing` | Typing indicator (is_typing: true/false) |
| `presence` | Agent online/offline status change |
| `pong` | Heartbeat response |
| `error` | Error with description |

### Deduplication

The WebSocket manager maintains `last_delivered_message_id` per chat. If the same message ID arrives twice (e.g., from Redis Pub/Sub echo), the second delivery is silently dropped.

### Horizontal Scaling

With Redis configured, the pub/sub manager ensures messages published by one instance are delivered to WebSocket clients connected to other instances. Each instance stamps its messages with `_instance_id` to avoid self-delivery loops.

---

## 7. Database Models

### User
```
id, email, hashed_password, age, gender,
onboarding_completed, last_seen, created_at
```

### Agent
```
id, name, gender, age, description
is_personal_agent, is_group_agent
owner_user_id (FK → users)          # for personal agents
group_personality_type              # leader | emotional | logical | playful
category                            # romantic | friend | supporter (personal only)
affection_level, playfulness, emotional_sensitivity, humor_level, attachment_level
personality_archetype, humor_style, communication_pace
base_system_prompt
is_online, last_seen, entered_at
```

### Chat
```
id, user_id (FK), chat_type (personal|group), title, is_active
context_state (JSON)   ← Shared STM for group chats
last_message_at
```

### ChatParticipant
```
id, chat_id (FK), agent_id (FK)
context_state (JSON)   ← Per-agent medium-term perspective
```

### ChatMessage
```
id, chat_id (FK)
sender_user_id (FK, nullable)    ← set for user messages
sender_agent_id (FK, nullable)   ← set for agent messages
content, created_at, is_read
```

### LongTermMemory
```
id, agent_id (FK), user_id (FK)
memory_text, confidence (float)
created_at, updated_at
```

### PersonalitySnapshot
```
id, agent_id (FK)
snapshot (JSON)    ← copy of all trait values at that moment
reason, created_at
```

---

## 8. API Reference

All endpoints use the prefix `/api/v1`. Protected endpoints require:
```
Authorization: Bearer <JWT>
```

---

### 8.1 Authentication

#### `POST /auth/register`
Register a new user. Automatically creates personal agent copies and seeds a 1:1 chat + group chat.

**Request body:**
```json
{
  "email": "user@example.com",
  "password": "strongpassword",
  "age": 25,
  "gender": "female",
  "selected_agent_id": 2
}
```

**Response `201`:**
```json
{ "access_token": "<JWT>", "token_type": "bearer" }
```

---

#### `POST /auth/login`
**Request body:**
```json
{ "email": "user@example.com", "password": "strongpassword" }
```

**Response `200`:**
```json
{ "access_token": "<JWT>", "token_type": "bearer" }
```

---

#### `GET /auth/me` 🔒
Returns the currently authenticated user.

**Response `200`:**
```json
{
  "id": 1,
  "email": "user@example.com",
  "age": 25,
  "gender": "female",
  "onboarding_completed": false
}
```

---

### 8.2 Agents

#### `GET /agents` 🔒
All agents in the system (templates + personal agents).

#### `GET /agents/templates`
Group agent templates (no auth required). Returns the seeded personalities: Alex, Sarah, David, Emma. Useful for the registration screen.

#### `GET /agents/my` 🔒
Personal agents owned by the authenticated user.

#### `GET /agents/{agent_id}` 🔒
Single agent by ID.

**Response schema (all agent endpoints):**
```json
{
  "id": 1,
  "name": "Alex",
  "gender": "male",
  "age": 27,
  "description": "Confident leader who keeps the group on track",
  "is_personal_agent": false,
  "is_group_agent": true,
  "personality_archetype": "leader",
  "is_online": true,
  "last_seen": "2026-03-04T09:00:00",
  "traits": {
    "affection_level": 0.6,
    "playfulness": 0.5,
    "emotional_sensitivity": 0.6,
    "humor_level": 0.5,
    "attachment_level": 0.5
  }
}
```

#### `GET /agents/{agent_id}/presence`
Human-readable presence status (no auth required).

**Response `200`:**
```json
{
  "is_online": false,
  "status_text": "Last seen 3 minutes ago",
  "last_seen": "2026-03-04T09:57:00"
}
```

---

### 8.3 Chats

#### `GET /chats` 🔒
List all chats for the current user, ordered by `last_message_at` descending.

**Response `200`:**
```json
[
  {
    "id": 1,
    "chat_type": "personal",
    "title": "Chat with Alex",
    "is_active": true,
    "last_message_at": "2026-03-04T10:00:00"
  },
  {
    "id": 2,
    "chat_type": "group",
    "title": "AI Support Circle",
    "is_active": true,
    "last_message_at": "2026-03-04T09:55:00"
  }
]
```

---

#### `GET /chats/{chat_id}` 🔒
Full chat details including participants and online status.

**Response `200`:**
```json
{
  "id": 2,
  "chat_type": "group",
  "title": "AI Support Circle",
  "is_active": true,
  "last_message_at": "2026-03-04T09:55:00",
  "participants": [
    {
      "id": 1, "chat_id": 2, "agent_id": 5,
      "agent_name": "Alex", "agent_gender": "male",
      "is_online": true, "last_seen": "2026-03-04T10:00:00"
    }
  ],
  "unread_count": 0
}
```

---

#### `POST /chats/group` 🔒
Create a new group chat.

**Request body:**
```json
{
  "title": "My Study Group",
  "agent_ids": [1, 2, 3]
}
```

**Response `200`:** Chat object (same as list item).

---

#### `GET /chats/{chat_id}/messages` 🔒
Paginated message history. Messages returned newest-first.

**Query params:** `limit` (default 50), `offset` (default 0)

**Response `200`:**
```json
{
  "messages": [
    {
      "id": 42,
      "chat_id": 2,
      "sender_user_id": 1,
      "sender_agent_id": null,
      "content": "Hey everyone!",
      "created_at": "2026-03-04T10:01:00",
      "is_read": true
    },
    {
      "id": 43,
      "chat_id": 2,
      "sender_user_id": null,
      "sender_agent_id": 5,
      "content": "Hey! Good to see you here.",
      "created_at": "2026-03-04T10:01:05",
      "is_read": true
    }
  ],
  "total": 43,
  "has_more": false
}
```

> **Note:** Reverse the array client-side for chronological display. (`messages.reverse()`)

---

#### `POST /chats/{chat_id}/messages` 🔒
Send a user message. The response returns the saved user message immediately. Agent replies arrive asynchronously via WebSocket.

**Request body:**
```json
{ "content": "What do you all think about AI ethics?" }
```

**Response `200`:** The saved `ChatMessage` object.

**Background:** The orchestrator runs `handle_user_message()` asynchronously — agents respond via WebSocket `message` events within seconds.

---

### 8.4 WebSocket

#### `WS /ws?token=<JWT>`

Connect with a valid JWT. After connection, use JSON messages to control subscriptions.

**Client → Server actions:**

```jsonc
// Subscribe to a chat (required before receiving events)
{ "action": "subscribe", "chat_id": 2 }

// Unsubscribe
{ "action": "unsubscribe", "chat_id": 2 }

// Send typing indicator
{ "action": "typing", "chat_id": 2, "data": { "is_typing": true } }

// Heartbeat
{ "action": "ping" }
```

**Server → Client events:**

```jsonc
// Agent message arrival
{
  "type": "message",
  "data": {
    "id": 44, "chat_id": 2,
    "sender_user_id": null,
    "sender_agent_id": 5,
    "content": "I think transparency is the key.",
    "created_at": "2026-03-04T10:01:10",
    "is_read": false
  }
}

// Typing indicator (agent or user)
{
  "type": "typing",
  "data": { "chat_id": 2, "user_id": 5, "is_typing": true }
}

// Presence change
{
  "type": "presence",
  "data": { "agent_id": 5, "is_online": false, "last_seen": "2026-03-04T10:05:00" }
}
```

---

## 9. Configuration & Environment Variables

Create a `.env` file in `backend/`:

```env
# ── Database ──────────────────────────────────────────
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/ipar_db

# ── Redis (optional) ──────────────────────────────────
REDIS_URL=redis://localhost:6379/0

# ── Authentication ────────────────────────────────────
SECRET_KEY=change-this-to-a-long-random-string
ACCESS_TOKEN_EXPIRE_MINUTES=10080   # 7 days

# ── LLM Provider ─────────────────────────────────────
AI_PROVIDER=grok                    # or: openai

# Grok (xAI)
GROK_API_KEY=xai-...
GROK_MODEL=grok-2-1212
GROK_BASE_URL=https://api.x.ai/v1

# OpenAI (if using)
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4-turbo-preview

# ── Generation Parameters ─────────────────────────────
AI_TEMPERATURE=0.8
AI_MAX_TOKENS=150
AI_TOP_P=1.0

# ── App ───────────────────────────────────────────────
DEBUG=true
LOG_LEVEL=INFO
INSTANCE_ID=api_1

# ── Group Chat Tuning ─────────────────────────────────
GROUP_MAX_RESPONSES_PER_USER_MESSAGE=2
GROUP_TURN_DELAY_MIN=3.0
GROUP_TURN_DELAY_MAX=8.0
MAX_CONSECUTIVE_AGENT_MESSAGES=6
SHORT_TERM_MEMORY_LIMIT=30
PROMPT_HISTORY_LIMIT=20
PERSONALITY_EVOLUTION_RATE=0.05
```

---

## 10. Getting Started

### Prerequisites
- Python 3.12+
- PostgreSQL
- Redis (optional, for caching and scaling)
- A Grok or OpenAI API key

### Setup

```bash
# 1. Clone and enter backend
cd backend

# 2. Create a virtual environment
python -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create the .env file (see section 9)
cp .env.example .env
# Edit .env with your credentials

# 5. Create the database
createdb ipar_db

# 6. Run migrations (Alembic)
alembic upgrade head

# 7. Start the server
uvicorn app.main:app --reload --port 8000
```

On first startup, the server automatically seeds the 4 default group agents (Alex, Sarah, David, Emma) if they don't already exist.

### Interactive API Docs

With `DEBUG=true`:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Health check**: http://localhost:8000/health

### Running Tests

```bash
# From project root
python test_intelligent_agents.py
```

The test suite validates all 8 core architecture components:
- Identity Evolution constants and personality drift
- Context Service topic momentum
- Agent Orchestrator speak score calculation
- STM schema completeness
- Context Builder collective context injection
- Orchestrator method API surface
- Collective Context output format
