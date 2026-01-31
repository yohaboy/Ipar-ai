# Quick Reference Guide

## 🎯 What We Built

### Core Architecture Components

#### 1. Database Models (`app/models/`)
All models use SQLAlchemy 2.0 with modern typed mappings.

**User Management:**
- `User` - Users with onboarding support
- `OnboardingQuestion` - Multi-step onboarding questions
- `OnboardingAnswer` - User answers

**Agent System:**
- `Agent` - AI personalities (personal + group)
  - Categories: romantic, friend, supporter
  - Group types: leader, emotional, logical, playful
- `AgentCategory` enum
- `GroupPersonalityType` enum

**Conversation:**
- `Chat` - Conversations (personal/group)
- `ChatMessage` - Messages with multi-message support
- `ChatParticipant` - Agent participation in chats
- `ChatType` enum
- `MessageType` enum

**Memory & Learning:**
- `LongTermMemory` - Facts, preferences, patterns
- `EpisodicMemory` - Important moments
- `PersonalitySnapshot` - Trait evolution tracking
- `MemoryType` enum

#### 2. AI Provider Abstraction (`app/providers/`)
Provider-agnostic design for easy LLM swapping.

**Files:**
- `base.py` - `BaseLLMProvider` abstract class
- `openai_provider.py` - OpenAI implementation
- `grok_provider.py` - Grok implementation
- `__init__.py` - `ProviderFactory` for selection

**Usage:**
```python
from app.providers import get_llm_provider

provider = get_llm_provider()  # Uses config setting
response = await provider.generate(messages=[...])
```

**Switch providers:**
```python
# In .env
AI_PROVIDER=openai  # or "grok"
```

#### 3. Prompt System (`app/prompts/`)
Layered prompt architecture.

**Global:**
- `governing.py` - Human-like behavior rules

**Categories:**
- `categories/romantic.py` - Romantic companion
- `categories/friend.py` - Best friend
- `categories/supporter.py` - Emotional supporter

**Group:**
- `group/group_rules.py` - Group chat dynamics
- `group/agent_personalities.py` - 4 agent personalities

**Usage:**
```python
from app.prompts.governing import get_governing_prompt
from app.prompts.categories.romantic import get_romantic_prompt

system_prompt = get_governing_prompt() + "\n\n" + get_romantic_prompt()
```

#### 4. Orchestration (`app/orchestration/`)
AI conversation orchestration.

**Files:**
- `message_splitter.py` - Splits long responses
- `context_builder.py` - Assembles prompts
- `response_generator.py` - Generates AI responses

**Usage:**
```python
from app.orchestration.context_builder import build_context
from app.orchestration.response_generator import generate_agent_response
from app.orchestration.message_splitter import message_splitter

# Build context
context = await build_context(
    db=db,
    agent=agent,
    user=user,
    recent_messages=messages,
    is_group=False
)

# Generate response
response = await generate_agent_response(context, agent)

# Split into messages
messages = message_splitter.split_into_messages(response)
```

---

## 📝 Configuration

### Environment Variables

```bash
# AI Provider
AI_PROVIDER=openai  # openai, grok, anthropic

# OpenAI
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4-turbo-preview

# Grok
GROK_API_KEY=...
GROK_MODEL=grok-2-1212

# AI Parameters
AI_TEMPERATURE=0.8
AI_MAX_TOKENS=150
AI_TOP_P=1.0

# Memory System
SHORT_TERM_MEMORY_LIMIT=20
LONG_TERM_MEMORY_CONFIDENCE_THRESHOLD=0.7
EPISODIC_MEMORY_IMPORTANCE_THRESHOLD=0.6
PERSONALITY_EVOLUTION_RATE=0.05

# Group Chat
GROUP_AGENT_COUNT=4
GROUP_MAX_RESPONSES_PER_USER_MESSAGE=2
GROUP_AGENT_RESPONSE_PROBABILITY=0.3
```

---

## 🗄️ Database Schema

### Key Relationships

```
User (1) ─────── (1) Agent (personal)
  │
  ├─── (N) Chat
  │      │
  │      ├─── (N) ChatMessage
  │      └─── (N) ChatParticipant ─── (1) Agent (group)
  │
  ├─── (N) LongTermMemory ─── (1) Agent
  ├─── (N) EpisodicMemory ─── (1) Agent
  └─── (N) OnboardingAnswer ─── (1) OnboardingQuestion

Agent (1) ─── (N) PersonalitySnapshot
```

### Enums

```python
# Agent categories
AgentCategory.ROMANTIC
AgentCategory.FRIEND
AgentCategory.SUPPORTER

# Group personalities
GroupPersonalityType.LEADER
GroupPersonalityType.EMOTIONAL
GroupPersonalityType.LOGICAL
GroupPersonalityType.PLAYFUL

# Chat types
ChatType.PERSONAL
ChatType.GROUP

# Message types
MessageType.TEXT
MessageType.SYSTEM

# Memory types
MemoryType.FACT
MemoryType.PREFERENCE
MemoryType.EMOTIONAL_PATTERN
```

---

## 🔄 Typical Flow

### Personal Chat Flow

```python
# 1. User sends message
user_message = "Hey, how are you?"

# 2. Get recent messages
recent_messages = await message_repo.get_recent(chat_id, limit=20)

# 3. Get memory context
memory_context = await memory_manager.get_relevant_memories(
    user_id=user.id,
    agent_id=agent.id
)

# 4. Build context
context = await build_context(
    db=db,
    agent=agent,
    user=user,
    recent_messages=recent_messages,
    memory_context=memory_context
)

# 5. Generate response
response = await generate_agent_response(context, agent)

# 6. Split into messages
messages = message_splitter.split_into_messages(response)

# 7. Save messages
for msg in messages:
    await message_repo.create(chat_id, agent.id, msg)

# 8. Update memory (background task)
background_tasks.add_task(memory_manager.update, chat_id, user_message)
```

### Group Chat Flow

```python
# 1. User sends message
user_message = "What do you all think?"

# 2. Determine which agents respond
responding_agents = await agent_scheduler.determine_responders(
    chat_id=chat_id,
    user_just_spoke=True,
    conversation_state=state
)

# 3. For each responding agent
for agent, priority in responding_agents:
    # Build context
    context = await build_context(
        db=db,
        agent=agent,
        user=user,
        recent_messages=recent_messages,
        is_group=True,
        other_agents=other_agents
    )
    
    # Generate response
    response = await generate_agent_response(context, agent)
    
    # Split and save
    messages = message_splitter.split_into_messages(response)
    for msg in messages:
        await message_repo.create(chat_id, agent.id, msg)
```

---

## 🧪 Testing

### Model Testing
```python
# Test user creation
user = User(
    email="test@example.com",
    hashed_password="...",
    gender="male",
    age=25,
    onboarding_completed=False
)

# Test agent creation
agent = Agent(
    name="Alex",
    gender="female",  # Opposite of user
    category=AgentCategory.ROMANTIC,
    is_personal_agent=True,
    owner_user_id=user.id
)
```

### Provider Testing
```python
# Test provider
provider = get_llm_provider()
assert await provider.is_available()

response = await provider.generate(
    messages=[
        {"role": "system", "content": "You are helpful"},
        {"role": "user", "content": "Hi"}
    ]
)
assert response
```

---

## 🚨 Common Issues & Solutions

### Issue: Provider not configured
```
Error: OpenAI client not initialized
```
**Solution:** Set `OPENAI_API_KEY` in `.env`

### Issue: Database relationship errors
```
Error: relationship not found
```
**Solution:** Ensure all models are imported in `models/__init__.py`

### Issue: Empty AI responses
```
Warning: Empty response from LLM
```
**Solution:** Check API key, rate limits, and prompt length

---

## 📚 Documentation Files

- `README.md` - Project overview and quick start
- `ARCHITECTURE.md` - Deep technical documentation
- `PROGRESS.md` - Implementation progress tracker
- `SESSION_SUMMARY.md` - This session's accomplishments
- `QUICK_REFERENCE.md` - This file

---

## 🎯 Next Steps

1. **Complete orchestration:**
   - `conversation_manager.py`
   - `group_manager.py`
   - `agent_scheduler.py`

2. **Implement memory system:**
   - `memory/memory_manager.py`
   - `memory/short_term_memory.py`
   - `memory/long_term_memory.py`
   - `memory/episodic_memory.py`
   - `memory/personality_evolution.py`

3. **Create database migration:**
   ```bash
   alembic revision --autogenerate -m "Rebuild architecture"
   alembic upgrade head
   ```

4. **Update repositories and services**

5. **Restructure API to v1**

6. **Write tests**

---

**Quick Start Command:**
```bash
# After completing remaining components
alembic upgrade head
uvicorn app.main:app --reload
```
