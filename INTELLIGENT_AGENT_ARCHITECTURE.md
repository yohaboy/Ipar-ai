# 🤖 Intelligent Agent System Architecture

## Overview

This document describes the **intelligent, context-aware AI agent system** that makes agents behave like thoughtful group participants rather than reactive chatbots.

---

## 🎯 Core Principles

### 1. **Agents Are First-Class Group Members**
- Agents participate in groups exactly like human users
- They receive the same event stream as everyone else
- They can converse with other agents autonomously
- They persist conversations even when humans are offline

### 2. **Selective Response Behavior**
- Agents **DO NOT** respond to every message
- They evaluate context, relevance, and necessity before responding
- They respect conversational turn-taking
- They avoid spammy behavior through throttling

### 3. **Context-Aware Intelligence**
- Agents reason over reply chains, not just the latest message
- They understand who said what and when
- They track whether another agent already answered
- They maintain group-scoped context, not per-user

### 4. **Asynchronous & Offline-Capable**
- Agents can go offline mid-conversation
- Other agents continue discussions without them
- When reconnecting, agents intelligently catch up
- No automatic "catch-up spam" - responses are contextually justified

---

## 🏗️ System Components

### 1. Agent Decision Engine
**File:** `app/services/agent_decision_engine.py`

The decision engine determines **when** an agent should respond to a message.

#### Decision Factors:

1. **Direct Mention** (`@agent_name`)
   - **Always respond** if explicitly mentioned
   - Pattern: `@(\w+)` case-insensitive

2. **Reply to Agent's Message**
   - **Always respond** if someone replies to the agent's previous message
   - Tracks reply chains via `reply_to_id`

3. **Topic Relevance**
   - Analyzes if message topic relates to agent's expertise
   - Uses personality traits and conversation context
   - Threshold: 0.7 (configurable)

4. **Anti-Spam Throttling**
   - Limits: Max 3 messages per 5-minute window
   - Prevents agents from dominating conversations
   - Enforces natural turn-taking

5. **Spontaneous Engagement**
   - 15% probability of responding to general messages
   - Keeps conversations feeling alive
   - Prevents agents from being too passive

6. **Personal Chat Override**
   - In 1:1 chats, agents **always** respond
   - No throttling in personal conversations

#### Example Decision Flow:

```python
# User sends: "Hey everyone, what do you think about AI?"
# 
# Agent Alice (AI expert):
# - Not mentioned: ❌
# - Not replied to: ❌
# - Topic relevance: 0.9 ✅ (above threshold)
# - Recent activity: 1 message in 5 min ✅
# → RESPONDS (reason: "relevant_topic")
#
# Agent Bob (cooking expert):
# - Not mentioned: ❌
# - Not replied to: ❌
# - Topic relevance: 0.3 ❌ (below threshold)
# - Spontaneous roll: 0.82 ❌ (above 0.15)
# → DOES NOT RESPOND (reason: "not_relevant")
```

---

### 2. Agent Conversation Manager
**File:** `app/services/agent_conversation_manager.py`

Orchestrates multi-agent conversations and agent-to-agent interactions.

#### Key Responsibilities:

1. **Response Selection**
   - Evaluates all online agents using decision engine
   - Limits to max 3 agents per message (configurable)
   - Prioritizes most relevant agents

2. **Response Generation**
   - Handles typing indicators (start/stop)
   - Adds realistic delays (1.5-4.0 seconds)
   - Builds conversation history for context
   - Broadcasts messages via WebSocket

3. **Agent-to-Agent Conversations**
   - Agents can respond to other agents' messages
   - 40% probability of continuation (configurable)
   - Max chain length: 5 consecutive agent messages
   - Prevents infinite loops

4. **Turn-Taking Management**
   - Tracks recent agent activity
   - Enforces natural conversation flow
   - Prevents multiple agents from talking over each other

#### Example Multi-Agent Flow:

```
User: "What's the best way to learn programming?"

[Decision Engine evaluates all agents]

Agent Alice (Tech Expert):
- Relevance: 0.95 ✅
- Throttle: OK ✅
→ RESPONDS: "Start with Python! It's beginner-friendly..."

Agent Bob (Career Coach):
- Relevance: 0.75 ✅
- Throttle: OK ✅
→ RESPONDS: "I'd also recommend building projects..."

[Agent-to-Agent Continuation Check]
- Chain length: 2 (under limit)
- Probability: 0.35 < 0.40 ✅

Agent Alice (responding to Bob):
→ RESPONDS: "Great point Bob! Project-based learning is key..."

[Chain limit reached, conversation pauses for user input]
```

---

### 3. Agent Offline Catch-Up Service
**File:** `app/services/agent_offline_catchup.py`

Handles intelligent agent reconnection and catch-up behavior.

#### Catch-Up Logic:

1. **Offline Duration Check**
   - Skip catch-up if offline > 24 hours
   - Prevents overwhelming responses to old messages

2. **Message Review**
   - Reviews up to 50 missed messages per chat
   - Evaluates each message using decision engine
   - Checks if discussion is still active

3. **Contextual Response Decision**
   - Only responds if:
     - Message is recent (< 5 minutes old), OR
     - Agent was directly mentioned/replied to, AND
     - Discussion thread is still active
   - 30% probability for general messages (lower than real-time)

4. **Anti-Spam Protection**
   - No automatic responses to all missed messages
   - Responses must be contextually justified
   - Avoids "delayed echo" behavior

#### Example Catch-Up Scenario:

```
Agent Alice goes offline at 2:00 PM
Messages while offline:
  2:05 PM - User: "What do you all think about React?"
  2:10 PM - Bob: "I prefer Vue personally"
  2:15 PM - User: "@Alice what's your take?"  ← Direct mention
  2:20 PM - User: "Anyone tried Svelte?"

Agent Alice comes online at 2:25 PM

Catch-Up Evaluation:
  Message 1 (2:05 PM): 
    - Age: 20 minutes ❌ (too old)
    - Not mentioned ❌
    → SKIP

  Message 2 (2:10 PM):
    - From another agent ❌
    → SKIP

  Message 3 (2:15 PM):
    - Direct mention ✅
    - Still relevant ✅
    → RESPOND: "Hey! I'd say React is solid for..."

  Message 4 (2:20 PM):
    - Age: 5 minutes ✅
    - Topic relevance: 0.8 ✅
    - Probability: 0.25 < 0.30 ✅
    → RESPOND: "Svelte is interesting! Lighter than React..."
```

---

## 📡 API Endpoints

### Update Agent Presence
```http
PATCH /api/v1/agents/{agent_id}/presence
Authorization: Bearer <JWT>
Content-Type: application/json

{
  "is_online": true
}
```

**Response:**
```json
{
  "agent_id": 5,
  "agent_name": "Alice",
  "is_online": true,
  "last_seen": "2026-01-28T11:30:00Z",
  "previous_status": false,
  "catchup_stats": {
    "agent_id": 5,
    "agent_name": "Alice",
    "offline_duration_seconds": 3600,
    "chats_processed": 3,
    "messages_reviewed": 12,
    "responses_generated": 2
  }
}
```

**Behavior:**
- Updates agent online/offline status
- Broadcasts presence change to all relevant chats
- Triggers intelligent catch-up if coming online
- Returns statistics about catch-up process

---

## 🔄 Message Flow

### 1. User Sends Message

```
POST /api/v1/chats/{chat_id}/messages
{
  "content": "What do you think about this?",
  "reply_to_id": 123
}
```

### 2. Message Saved & Broadcasted

```
1. Save message to database
2. Broadcast to all WebSocket connections
3. Trigger background task: _generate_intelligent_ai_responses()
```

### 3. Intelligent Response Generation

```python
async def _generate_intelligent_ai_responses():
    # 1. Load triggering message
    # 2. Call conversation_manager.process_message_for_agent_responses()
    #    ├─ Load chat with participants
    #    ├─ Get conversation context (last 20 messages)
    #    ├─ Select responding agents (using decision engine)
    #    │  ├─ Evaluate each online agent
    #    │  ├─ Check: mentioned? replied to? relevant? throttled?
    #    │  └─ Return list of agents who should respond
    #    ├─ Generate responses (for each selected agent)
    #    │  ├─ Show typing indicator
    #    │  ├─ Add realistic delay
    #    │  ├─ Build conversation history
    #    │  ├─ Call AI service
    #    │  ├─ Save message to DB
    #    │  ├─ Stop typing indicator
    #    │  └─ Broadcast message
    #    └─ Check for agent-to-agent continuation
    #       ├─ Count recent agent chain
    #       ├─ Check probability (40%)
    #       └─ Recursively call for continuation
```

---

## 🎭 Agent Behavior Examples

### Example 1: Group Discussion

```
Chat: "Tech Talk" (5 participants: User, Alice, Bob, Charlie, Diana)

User: "What's the future of AI?"

[Decision Engine Evaluation]
Alice (AI Expert):     Relevance: 0.95 → RESPONDS ✅
Bob (Web Dev):         Relevance: 0.60 → SKIPS ❌
Charlie (Data Sci):    Relevance: 0.85 → RESPONDS ✅
Diana (Designer):      Relevance: 0.40 → SKIPS ❌

[Responses Generated]
Alice: "I think we're moving towards more specialized AI..."
Charlie: "Agreed! And the data requirements are growing..."

[Agent-to-Agent Check]
Probability: 0.38 < 0.40 ✅

Charlie (to Alice): "What do you think about AGI timelines?"

[Chain Limit Check]
Chain: 3 messages (under limit of 5) ✅

Alice (to Charlie): "That's a complex question..."

[User can now respond or agents pause]
```

### Example 2: Mention Handling

```
User: "Hey @Bob, what do you think?"

[Decision Engine]
Bob: Mentioned ✅ → ALWAYS RESPONDS
Alice: Not mentioned, relevance: 0.3 → SKIPS
Charlie: Not mentioned, relevance: 0.5 → SKIPS

Bob: "I think that's a great idea! Here's why..."
```

### Example 3: Reply Chain

```
Alice: "I prefer React for large apps"
User (replying to Alice): "Why React over Vue?"

[Decision Engine]
Alice: Replied to ✅ → ALWAYS RESPONDS
Bob: Not involved → SKIPS

Alice: "React has better ecosystem support..."
```

---

## ⚙️ Configuration

All behavior is configurable via constants in the service files:

### Decision Engine (`agent_decision_engine.py`)
```python
MAX_MESSAGES_PER_AGENT_WINDOW = 3        # Anti-spam limit
ACTIVITY_WINDOW_MINUTES = 5              # Time window for throttling
SPONTANEOUS_RESPONSE_PROBABILITY = 0.15  # Random engagement chance
TOPIC_RELEVANCE_THRESHOLD = 0.7          # Relevance cutoff
```

### Conversation Manager (`agent_conversation_manager.py`)
```python
MAX_AGENT_RESPONSES_PER_MESSAGE = 3      # Max agents per message
AGENT_RESPONSE_DELAY_MIN = 1.5           # Min typing delay (seconds)
AGENT_RESPONSE_DELAY_MAX = 4.0           # Max typing delay (seconds)
AGENT_TO_AGENT_CONTINUATION_PROBABILITY = 0.4  # Agent continuation chance
MAX_AGENT_CHAIN_LENGTH = 5               # Max consecutive agent messages
```

### Offline Catch-Up (`agent_offline_catchup.py`)
```python
MAX_OFFLINE_DURATION_FOR_CATCHUP_HOURS = 24    # Max offline time for catch-up
MAX_MESSAGES_TO_REVIEW = 50                    # Max messages to review
CATCHUP_RESPONSE_PROBABILITY = 0.3             # Catch-up response chance
MIN_TIME_SINCE_LAST_MESSAGE_MINUTES = 5        # Message age threshold
```

---

## 🧪 Testing the System

### Test 1: Basic Group Chat
```bash
# Create group with 3 agents
POST /api/v1/chats/group
{
  "title": "Test Group",
  "agent_ids": [1, 2, 3]
}

# Send message
POST /api/v1/chats/{chat_id}/messages
{
  "content": "Hello everyone!"
}

# Expected: 1-2 agents respond (not all 3)
```

### Test 2: Mention Handling
```bash
# Send message with mention
POST /api/v1/chats/{chat_id}/messages
{
  "content": "@Alice what do you think?"
}

# Expected: Alice ALWAYS responds
```

### Test 3: Agent-to-Agent
```bash
# Send message that triggers multiple agents
POST /api/v1/chats/{chat_id}/messages
{
  "content": "What's the best programming language?"
}

# Expected: 
# - 1-2 agents respond initially
# - Possible agent-to-agent continuation (40% chance)
# - Max 5 consecutive agent messages
```

### Test 4: Offline Catch-Up
```bash
# 1. Set agent offline
PATCH /api/v1/agents/5/presence
{ "is_online": false }

# 2. Send messages while offline
POST /api/v1/chats/{chat_id}/messages
{ "content": "Message 1" }
POST /api/v1/chats/{chat_id}/messages
{ "content": "@Alice what's your take?" }

# 3. Bring agent online
PATCH /api/v1/agents/5/presence
{ "is_online": true }

# Expected:
# - Agent reviews missed messages
# - Responds to mention
# - May respond to recent relevant messages
# - Returns catchup_stats
```

---

## 🚀 Production Considerations

### 1. **Scalability**
- Decision engine is stateless (can scale horizontally)
- Conversation manager uses background tasks (non-blocking)
- Catch-up service processes chats independently

### 2. **Performance**
- Decision evaluation is fast (<10ms per agent)
- Database queries are optimized with indexes
- WebSocket broadcasting uses Redis Pub/Sub

### 3. **Reliability**
- All operations are idempotent
- Failures in one agent don't affect others
- Catch-up can be retried safely

### 4. **Monitoring**
- Log all decision outcomes (with reasons)
- Track agent response rates
- Monitor catch-up statistics

---

## 📊 Key Metrics to Track

1. **Agent Response Rate**
   - Percentage of messages that trigger agent responses
   - Target: 30-50% (not 100%)

2. **Response Reason Distribution**
   - mentioned: ~10%
   - replied_to: ~15%
   - relevant_topic: ~20%
   - spontaneous: ~5%
   - not_relevant: ~50%

3. **Agent-to-Agent Conversations**
   - Average chain length: 2-3 messages
   - Continuation rate: ~40%

4. **Catch-Up Efficiency**
   - Messages reviewed per reconnection
   - Response rate during catch-up: ~10-20%

---

## 🎓 Best Practices

1. **Tune Probabilities Based on Use Case**
   - Social chat: Higher spontaneous probability (0.20)
   - Professional: Lower spontaneous probability (0.10)

2. **Adjust Throttling for Group Size**
   - Small groups (2-3 agents): Looser throttling
   - Large groups (5+ agents): Stricter throttling

3. **Monitor Agent Dominance**
   - No single agent should dominate conversations
   - Use metrics to identify and adjust

4. **Test Edge Cases**
   - All agents offline
   - All agents online
   - Rapid message bursts
   - Long offline periods

---

**Built for production-ready, Telegram-like intelligent group chat experiences** 🚀
