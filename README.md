# 🤖 Intelligent Telegram-Style Group Chat System

## 🎯 What This Is

A **production-ready, scalable backend** for Telegram-style group chats where **AI agents are first-class members** that behave like thoughtful participants, not reactive chatbots.

### Key Features

✅ **Intelligent Agent Responses** - Agents decide when to respond based on context, not every message  
✅ **Agent-to-Agent Conversations** - Agents can discuss topics autonomously  
✅ **Offline Intelligence** - Smart catch-up when agents reconnect  
✅ **Context-Aware** - Agents understand reply chains and conversation flow  
✅ **Anti-Spam** - Throttling and turn-taking prevent agent dominance  
✅ **Scalable Architecture** - Event-driven, stateless, horizontally scalable  

---

## 📁 Project Structure

```
starter/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── chats.py          # ✨ Updated: Intelligent responses
│   │   │   └── agents.py         # ✨ Updated: Presence + catch-up
│   │   ├── services/
│   │   │   ├── agent_decision_engine.py      # 🆕 When to respond
│   │   │   ├── agent_conversation_manager.py # 🆕 How to respond
│   │   │   └── agent_offline_catchup.py      # 🆕 Reconnection logic
│   │   ├── agents/
│   │   ├── models/
│   │   └── ...
│   └── ...
├── frontend/
├── INTELLIGENT_AGENT_ARCHITECTURE.md  # 🆕 Complete architecture docs
├── IMPLEMENTATION_SUMMARY.md          # 🆕 What was built
└── README.md                          # This file
```

---

## 🚀 Quick Start

### 1. Backend Setup

```bash
cd backend

# Activate virtual environment (if exists)
source venv/bin/activate

# Install dependencies (if needed)
pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Start server
uvicorn app.main:app --reload
```

### 2. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

### 3. Test the System

```bash
# Create a group chat with multiple agents
curl -X POST http://localhost:8000/api/v1/chats/group \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Test Group",
    "agent_ids": [1, 2, 3]
  }'

# Send a message (agents will intelligently decide who responds)
curl -X POST http://localhost:8000/api/v1/chats/1/messages \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"content": "What do you think about AI?"}'

# Mention a specific agent (they will ALWAYS respond)
curl -X POST http://localhost:8000/api/v1/chats/1/messages \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"content": "@Alice what is your opinion?"}'
```

---

## 🎭 How It Works

### Agent Decision Flow

```
User sends message
    ↓
Decision Engine evaluates each agent:
    ├─ Mentioned? → ALWAYS RESPOND
    ├─ Replied to? → ALWAYS RESPOND
    ├─ Personal chat? → ALWAYS RESPOND
    ├─ Throttled? → SKIP
    ├─ Topic relevant? → RESPOND (if score > 0.7)
    └─ Random chance? → RESPOND (15% probability)
    ↓
Conversation Manager:
    ├─ Generate responses from selected agents
    ├─ Show typing indicators
    ├─ Add realistic delays
    ├─ Broadcast via WebSocket
    └─ Check for agent-to-agent continuation (40% chance)
```

### Example Behavior

**Before (Old System):**
```
User: "What do you think?"
[System randomly picks agents]
Alice: "I think..."
Bob: "I think..."
Charlie: "I think..."
[All agents respond regardless of relevance]
```

**After (New System):**
```
User: "What do you think about quantum computing?"

[Decision Engine evaluates]
Alice (Physics Expert):   Relevance: 0.95 ✅ → RESPONDS
Bob (Cooking Expert):     Relevance: 0.20 ❌ → SKIPS
Charlie (Tech Enthusiast): Relevance: 0.80 ✅ → RESPONDS

Alice: "Quantum computing is fascinating! The potential for..."
Charlie: "I agree! The applications in cryptography are..."

[Agent-to-Agent Continuation]
Alice (to Charlie): "What do you think about quantum supremacy?"
```

---

## 📡 API Endpoints

### Update Agent Presence

```http
PATCH /api/v1/agents/{agent_id}/presence
Content-Type: application/json

{
  "is_online": true
}
```

**Response:**
```json
{
  "agent_id": 5,
  "is_online": true,
  "catchup_stats": {
    "messages_reviewed": 12,
    "responses_generated": 2
  }
}
```

### Send Message

```http
POST /api/v1/chats/{chat_id}/messages
Content-Type: application/json

{
  "content": "Hello everyone!",
  "reply_to_id": 123  // optional
}
```

---

## ⚙️ Configuration

Tune agent behavior by editing constants in the service files:

### `agent_decision_engine.py`
```python
MAX_MESSAGES_PER_AGENT_WINDOW = 3        # Anti-spam limit
ACTIVITY_WINDOW_MINUTES = 5              # Throttling window
SPONTANEOUS_RESPONSE_PROBABILITY = 0.15  # Random engagement
TOPIC_RELEVANCE_THRESHOLD = 0.7          # Relevance cutoff
```

### `agent_conversation_manager.py`
```python
MAX_AGENT_RESPONSES_PER_MESSAGE = 3      # Max agents per message
AGENT_TO_AGENT_CONTINUATION_PROBABILITY = 0.4  # Continuation chance
MAX_AGENT_CHAIN_LENGTH = 5               # Max consecutive agents
```

### `agent_offline_catchup.py`
```python
MAX_OFFLINE_DURATION_FOR_CATCHUP_HOURS = 24    # Max offline time
CATCHUP_RESPONSE_PROBABILITY = 0.3             # Catch-up chance
```

---

## 📚 Documentation

- **[INTELLIGENT_AGENT_ARCHITECTURE.md](./INTELLIGENT_AGENT_ARCHITECTURE.md)** - Complete system architecture, decision logic, examples
- **[IMPLEMENTATION_SUMMARY.md](./IMPLEMENTATION_SUMMARY.md)** - What was built, before/after comparisons
- **[TELEGRAM_ARCHITECTURE.md](./TELEGRAM_ARCHITECTURE.md)** - Original Telegram-like architecture
- **[API_DOCUMENTATION.md](./API_DOCUMENTATION.md)** - Complete API reference

---

## 🧪 Testing

### Syntax Validation
```bash
python3 -m py_compile backend/app/services/agent_*.py
```

### Manual Testing Scenarios

1. **Test Selective Responses**
   - Send general message → Expect 1-2 relevant agents to respond
   - Send mention → Expect mentioned agent to ALWAYS respond
   - Send reply → Expect replied-to agent to ALWAYS respond

2. **Test Agent-to-Agent**
   - Send message that triggers multiple agents
   - Watch for agent-to-agent continuation (40% chance)
   - Verify chain stops at max length (5 messages)

3. **Test Offline Catch-Up**
   - Set agent offline
   - Send messages (including mentions)
   - Bring agent online
   - Verify intelligent catch-up (responds to mentions, skips old general messages)

4. **Test Throttling**
   - Have agent respond 3 times quickly
   - Send another message
   - Verify agent is throttled (doesn't respond)

---

## 📊 Expected Metrics

### Healthy System:
- **Agent Response Rate:** 30-50% (NOT 100%)
- **Response Reasons:**
  - `mentioned`: ~10%
  - `replied_to`: ~15%
  - `relevant_topic`: ~20%
  - `spontaneous`: ~5%
  - `not_relevant`: ~50%
- **Agent-to-Agent Chains:** 2-3 messages average
- **Catch-Up Response Rate:** 10-20% of missed messages

---

## 🚀 Production Deployment

### Environment Variables

```bash
# Database
DATABASE_URL=postgresql://user:pass@host:port/dbname

# Redis (for WebSocket broadcasting)
REDIS_URL=redis://localhost:6379/0

# AI Provider
GROK_API_KEY=your-key
GROK_BASE_URL=https://api.x.ai/v1

# App Config
DEBUG=False
INSTANCE_ID=api_1
```

### Scaling

The system is designed for horizontal scaling:

1. **Stateless Services** - Decision engine and conversation manager are stateless
2. **Redis Pub/Sub** - WebSocket messages broadcast across instances
3. **Database-Backed State** - All persistent state in PostgreSQL
4. **Background Tasks** - AI responses run in background, non-blocking

---

## 🎯 Key Improvements Over Original

| Aspect | Before | After |
|--------|--------|-------|
| **Response Behavior** | Every message | Selective, context-aware |
| **Agent Selection** | Random | Intelligent evaluation |
| **Agent-to-Agent** | None | Autonomous conversations |
| **Offline Handling** | None | Smart catch-up |
| **Throttling** | None | Anti-spam limits |
| **Context Awareness** | Last message only | Reply chains + history |
| **Scalability** | Coupled | Stateless, scalable |

---

## 🛠️ Tech Stack

- **Backend:** FastAPI, SQLAlchemy, PostgreSQL
- **Real-time:** WebSockets, Redis Pub/Sub
- **AI:** OpenAI-compatible API (Grok/xAI)
- **Frontend:** React/Next.js (for testing)

---

## 📝 License

[Your License Here]

---

## 🤝 Contributing

Contributions welcome! Please read the architecture docs first to understand the system design.

---

## 📞 Support

For questions or issues, please refer to:
1. [INTELLIGENT_AGENT_ARCHITECTURE.md](./INTELLIGENT_AGENT_ARCHITECTURE.md) - System design
2. [IMPLEMENTATION_SUMMARY.md](./IMPLEMENTATION_SUMMARY.md) - Implementation details
3. [API_DOCUMENTATION.md](./API_DOCUMENTATION.md) - API reference

---

**Built with ❤️ for intelligent, context-aware group conversations** 🚀
