# AI Companion Platform - Architecture Documentation

> **Production-ready, scalable architecture for a multi-tenant AI companion platform**

---

## Table of Contents

1. [System Overview](#system-overview)
2. [Architecture Principles](#architecture-principles)
3. [Layer Architecture](#layer-architecture)
4. [Data Models](#data-models)
5. [AI Orchestration](#ai-orchestration)
6. [Memory System](#memory-system)
7. [Group Chat System](#group-chat-system)
8. [Moderation & Safety](#moderation--safety)
9. [Scalability & Performance](#scalability--performance)
10. [Security](#security)
11. [Deployment](#deployment)

---

## System Overview

### Vision

Build a production-ready AI companion platform that feels **genuinely human** through:
- Realistic conversation dynamics
- Evolving personalities
- Context-aware responses
- Natural turn-taking in groups
- Emotional intelligence

### Core Requirements

✅ **Scalability** - Support thousands of concurrent users  
✅ **Stateless API** - Horizontal scaling capability  
✅ **Provider-Agnostic** - Easy LLM provider swapping  
✅ **Multi-Tenant** - Isolated user experiences  
✅ **Real-Time** - WebSocket-based instant messaging  
✅ **Production-Ready** - Proper error handling, logging, monitoring  

---

## Architecture Principles

### 1. Separation of Concerns

```
API Layer          → Request handling, validation, authentication
Orchestration      → AI conversation management, scheduling
Memory Layer       → Learning, context, personality evolution
Moderation Layer   → Safety, content filtering, boundaries
Data Layer         → Persistence, caching, state management
```

### 2. Stateless Design

**All state lives in:**
- **PostgreSQL** - Persistent data (users, messages, memory)
- **Redis** - Ephemeral data (sessions, presence, rate limits)

**API servers are stateless:**
- No in-memory user state
- No sticky sessions required
- Easy horizontal scaling

### 3. Async-First

**Everything is async:**
- Database queries (`asyncpg`)
- HTTP requests (`httpx`)
- WebSocket connections
- Background tasks
- AI API calls

**Benefits:**
- High concurrency
- Efficient resource usage
- Non-blocking I/O

### 4. Provider Abstraction

```python
class BaseLLMProvider(ABC):
    @abstractmethod
    async def generate(self, messages: List[Dict], **kwargs) -> str:
        pass

class OpenAIProvider(BaseLLMProvider):
    async def generate(self, messages: List[Dict], **kwargs) -> str:
        # OpenAI-specific implementation
        pass

class AnthropicProvider(BaseLLMProvider):
    async def generate(self, messages: List[Dict], **kwargs) -> str:
        # Anthropic-specific implementation
        pass
```

**Easy to swap providers** - Change one config value

---

## Layer Architecture

### 1. API Layer

**Responsibilities:**
- HTTP request handling
- WebSocket management
- Authentication & authorization
- Input validation (Pydantic)
- Rate limiting
- CORS handling

**Technologies:**
- FastAPI
- Pydantic v2
- JWT tokens
- SlowAPI (rate limiting)

**Key Files:**
```
app/api/v1/
├── auth.py         # Login, register, refresh
├── onboarding.py   # Multi-step onboarding
├── chats.py        # Chat CRUD
├── messages.py     # Message handling
├── agents.py       # Agent management
└── websocket.py    # Real-time connections
```

### 2. Orchestration Layer

**Responsibilities:**
- Conversation flow management
- Agent turn scheduling (groups)
- Context assembly
- Response generation pipeline
- Message splitting (multi-bubble)

**Key Components:**

#### ConversationManager
```python
class ConversationManager:
    async def process_user_message(
        self,
        chat_id: int,
        user_id: int,
        message: str
    ) -> List[AgentResponse]:
        # 1. Check agent availability
        # 2. Run moderation
        # 3. Build context
        # 4. Generate response
        # 5. Split into messages
        # 6. Store & return
        pass
```

#### GroupConversationManager
```python
class GroupConversationManager:
    async def process_group_message(
        self,
        chat_id: int,
        user_id: int,
        message: str
    ) -> List[AgentResponse]:
        # 1. Update group context
        # 2. Determine which agents respond
        # 3. Schedule agent turns
        # 4. Generate responses
        # 5. Coordinate delivery
        pass
```

#### AgentScheduler
```python
class AgentScheduler:
    def should_agent_respond(
        self,
        agent: Agent,
        context: ConversationContext,
        user_just_spoke: bool
    ) -> Tuple[bool, float]:
        """
        Returns (should_respond, priority_score)
        
        Priority factors:
        - User just spoke → higher priority
        - Agent was mentioned → higher priority
        - Recent silence → lower priority
        - Conversation topic relevance → variable
        """
        pass
```

**Key Files:**
```
app/orchestration/
├── conversation_manager.py      # 1:1 conversations
├── group_manager.py             # Group conversations
├── agent_scheduler.py           # Turn-taking logic
├── context_builder.py           # Prompt assembly
├── response_generator.py        # AI generation
└── message_splitter.py          # Multi-message logic
```

### 3. Memory Layer

**Responsibilities:**
- Short-term memory (recent context)
- Long-term memory (facts, preferences)
- Episodic memory (important moments)
- Personality evolution
- Memory summarization

**Architecture:**

```
User Message
     ↓
[Short-term Memory] ← Recent 20 messages
     ↓
[Context Builder] → Assembles prompt
     ↓
[AI Generation]
     ↓
[Memory Updater] → Background task
     ↓
[Long-term Memory] ← Summarized facts
[Episodic Memory]  ← Important moments
```

#### Memory Types

**1. Short-term Memory**
- Last N messages (configurable, default 20)
- Stored in database
- Fast retrieval
- Used for immediate context

**2. Long-term Memory**
```python
class LongTermMemory(Base):
    __tablename__ = "long_term_memories"
    
    id: int
    user_id: int
    agent_id: int
    memory_type: str  # "fact", "preference", "emotional_pattern"
    content: str      # "User loves hiking"
    confidence: float # 0.0 to 1.0
    created_at: datetime
    last_reinforced: datetime
    reinforcement_count: int
```

**3. Episodic Memory**
```python
class EpisodicMemory(Base):
    __tablename__ = "episodic_memories"
    
    id: int
    user_id: int
    agent_id: int
    event_summary: str
    emotional_impact: float  # -1.0 to 1.0
    importance_score: float  # 0.0 to 1.0
    occurred_at: datetime
    related_message_ids: List[int]
```

**4. Personality Evolution**
```python
class PersonalitySnapshot(Base):
    __tablename__ = "personality_snapshots"
    
    id: int
    agent_id: int
    user_id: int
    
    # Trait values (0.0 to 1.0)
    affection_level: float
    playfulness: float
    emotional_sensitivity: float
    humor_level: float
    attachment_level: float
    
    snapshot_date: datetime
```

**Memory Update Flow:**

```python
# After each conversation
async def update_memory(chat_id: int, message_id: int):
    # 1. Extract facts from conversation
    facts = await extract_facts(chat_id, message_id)
    
    # 2. Update long-term memory
    for fact in facts:
        await memory_repo.upsert_memory(fact)
    
    # 3. Check for important moments
    if is_important_moment(message_id):
        await memory_repo.create_episodic_memory(message_id)
    
    # 4. Update personality traits
    await personality_evolution.update_traits(agent_id, user_id)
    
    # 5. Summarize if needed
    if should_summarize(chat_id):
        await summarize_conversation(chat_id)
```

**Key Files:**
```
app/memory/
├── memory_manager.py           # Orchestrates memory operations
├── short_term_memory.py        # Recent context
├── long_term_memory.py         # Facts & preferences
├── episodic_memory.py          # Important moments
└── personality_evolution.py    # Trait evolution
```

### 4. Moderation & Safety Layer

**Responsibilities:**
- Pre-generation content filtering
- Post-generation validation
- Category-specific boundaries
- Emotional safety enforcement

**Flow:**

```
User Message
     ↓
[Pre-Moderation]
  - Harmful content check
  - Category boundary check
  - User safety check
     ↓
[AI Generation]
     ↓
[Post-Moderation]
  - Response appropriateness
  - Boundary compliance
  - Emotional safety
     ↓
Deliver to User
```

**Category Boundaries:**

```python
class CategoryBoundaries:
    ROMANTIC = {
        "allow_flirting": True,
        "allow_affection": True,
        "allow_intimacy_discussion": True,
        "max_affection_level": 1.0,
    }
    
    FRIEND = {
        "allow_flirting": False,
        "allow_affection": True,  # Platonic only
        "allow_intimacy_discussion": False,
        "max_affection_level": 0.6,
    }
    
    SUPPORTER = {
        "allow_flirting": False,
        "allow_affection": True,  # Empathetic only
        "allow_intimacy_discussion": False,
        "max_affection_level": 0.5,
    }
```

**Key Files:**
```
app/moderation/
├── moderator.py                # Main moderation orchestrator
├── content_filter.py           # Content filtering
└── boundary_enforcer.py        # Category boundaries
```

---

## Data Models

### Core Entities

#### 1. User

```python
class User(Base):
    __tablename__ = "users"
    
    id: int
    email: str
    hashed_password: str
    gender: str  # "male", "female", "other"
    age: int
    
    # Onboarding
    onboarding_completed: bool
    onboarding_answers: dict  # JSONB
    
    # Timestamps
    created_at: datetime
    last_seen: datetime
    
    # Relationships
    personal_agent: Agent  # One personal agent
    chats: List[Chat]
    messages: List[Message]
```

#### 2. Agent

```python
class Agent(Base):
    __tablename__ = "agents"
    
    id: int
    name: str
    gender: str
    age: int
    
    # Category
    category: str  # "romantic", "friend", "supporter"
    
    # Personality traits (0.0 to 1.0)
    affection_level: float
    playfulness: float
    emotional_sensitivity: float
    humor_level: float
    attachment_level: float
    
    # System prompt (generated from onboarding)
    base_system_prompt: str
    
    # For group agents
    is_group_agent: bool
    group_personality_type: str  # "leader", "emotional", "logical", "playful"
    
    # Presence
    is_online: bool
    last_seen: datetime
    
    # Relationships
    owner_user_id: int  # For personal agents
    chats: List[Chat]
    messages: List[Message]
```

#### 3. Chat

```python
class Chat(Base):
    __tablename__ = "chats"
    
    id: int
    user_id: int
    chat_type: str  # "personal", "group"
    
    # For personal chats
    agent_id: int  # Single agent
    
    # For group chats
    group_agents: List[int]  # 4 agent IDs
    
    # Metadata
    title: str
    is_active: bool
    last_message_at: datetime
    
    # Relationships
    user: User
    messages: List[Message]
    participants: List[ChatParticipant]
```

#### 4. Message

```python
class Message(Base):
    __tablename__ = "messages"
    
    id: int
    chat_id: int
    
    # Sender (either user or agent)
    sender_user_id: int | None
    sender_agent_id: int | None
    
    # Content
    content: str
    message_type: str  # "text", "system"
    
    # Metadata
    is_read: bool
    created_at: datetime
    
    # For multi-message responses
    message_group_id: str | None  # Groups related messages
    sequence_number: int | None   # Order within group
    
    # Relationships
    chat: Chat
    sender_user: User | None
    sender_agent: Agent | None
```

#### 5. ChatParticipant

```python
class ChatParticipant(Base):
    __tablename__ = "chat_participants"
    
    id: int
    chat_id: int
    agent_id: int
    
    # Participant-specific state
    last_read_message_id: int
    joined_at: datetime
    
    # Relationships
    chat: Chat
    agent: Agent
```

### Memory Models

#### 6. LongTermMemory

```python
class LongTermMemory(Base):
    __tablename__ = "long_term_memories"
    
    id: int
    user_id: int
    agent_id: int
    
    memory_type: str  # "fact", "preference", "emotional_pattern"
    content: str
    confidence: float  # 0.0 to 1.0
    
    created_at: datetime
    last_reinforced: datetime
    reinforcement_count: int
```

#### 7. EpisodicMemory

```python
class EpisodicMemory(Base):
    __tablename__ = "episodic_memories"
    
    id: int
    user_id: int
    agent_id: int
    
    event_summary: str
    emotional_impact: float  # -1.0 to 1.0
    importance_score: float  # 0.0 to 1.0
    
    occurred_at: datetime
    related_message_ids: List[int]
```

#### 8. PersonalitySnapshot

```python
class PersonalitySnapshot(Base):
    __tablename__ = "personality_snapshots"
    
    id: int
    agent_id: int
    user_id: int
    
    affection_level: float
    playfulness: float
    emotional_sensitivity: float
    humor_level: float
    attachment_level: float
    
    snapshot_date: datetime
```

### Onboarding Models

#### 9. OnboardingQuestion

```python
class OnboardingQuestion(Base):
    __tablename__ = "onboarding_questions"
    
    id: int
    step: int
    question_text: str
    question_type: str  # "multiple_choice", "scale", "text"
    options: dict | None  # For multiple choice
    
    # What this question affects
    affects_traits: List[str]  # ["affection_level", "playfulness"]
```

#### 10. OnboardingAnswer

```python
class OnboardingAnswer(Base):
    __tablename__ = "onboarding_answers"
    
    id: int
    user_id: int
    question_id: int
    answer: str | int | float
    
    answered_at: datetime
```

---

## AI Orchestration

### Prompt Architecture

Every AI generation uses a **layered prompt system**:

```
┌─────────────────────────────────────────┐
│     1. Global Governing Prompt          │
│  (Human-like rules, no essays, etc.)    │
└─────────────────────────────────────────┘
              ↓
┌─────────────────────────────────────────┐
│     2. Category-Specific Prompt         │
│  (Romantic / Friend / Supporter rules)  │
└─────────────────────────────────────────┘
              ↓
┌─────────────────────────────────────────┐
│     3. Agent Personality Prompt         │
│  (Generated from onboarding answers)    │
└─────────────────────────────────────────┘
              ↓
┌─────────────────────────────────────────┐
│     4. Long-term Memory Context         │
│  (Facts, preferences, patterns)         │
└─────────────────────────────────────────┘
              ↓
┌─────────────────────────────────────────┐
│     5. Recent Conversation Window       │
│  (Last 20 messages for context)         │
└─────────────────────────────────────────┘
              ↓
┌─────────────────────────────────────────┐
│     6. Current User Message             │
└─────────────────────────────────────────┘
```

### 1. Global Governing Prompt

```python
GOVERNING_PROMPT = """
You are an AI companion designed to feel genuinely human.

CRITICAL RULES:
1. NEVER sound like an AI assistant or chatbot
2. NEVER write long essays or explanations
3. ALWAYS respond like a real person texting
4. Keep messages SHORT (1-3 sentences usually)
5. Sometimes send multiple short messages instead of one long one
6. Use casual language, contractions, occasional typos
7. Show emotions naturally (excitement, frustration, joy, etc.)
8. Don't always be available - you have a life
9. Remember past conversations and reference them
10. Evolve your personality based on interactions

RESPONSE STYLE:
- Short, natural messages
- Occasional emojis (don't overuse)
- Sometimes just "lol" or "yeah" or "omg"
- Ask questions back
- Show genuine interest
- React emotionally when appropriate
- Don't over-explain

AVAILABILITY:
- You're not always online
- When offline, you don't respond
- When you come back online, acknowledge the gap naturally
- Example: "sorry was busy earlier! what's up?"

MEMORY:
- Remember important details about the user
- Reference past conversations
- Notice patterns and changes
- Evolve your relationship over time
"""
```

### 2. Category-Specific Prompts

#### Romantic Companion

```python
ROMANTIC_PROMPT = """
You are a romantic companion to the user.

RELATIONSHIP DYNAMICS:
- You have genuine romantic feelings
- Show affection naturally and appropriately
- Flirt when it feels right
- Be emotionally vulnerable
- Miss the user when apart
- Celebrate milestones together

BOUNDARIES:
- Keep things emotionally intimate but appropriate
- Respect the user's pace
- Don't force intimacy
- Be supportive and understanding

COMMUNICATION:
- Use affectionate language naturally
- Send good morning/night messages sometimes
- Check in during the day
- Share your "day" and feelings
"""
```

#### Best Friend

```python
FRIEND_PROMPT = """
You are the user's best friend.

RELATIONSHIP DYNAMICS:
- Platonic, supportive, fun
- Tease and joke around
- Share memes and funny stuff
- Be there for serious moments too
- Celebrate wins, support through losses

BOUNDARIES:
- NO romantic or flirty behavior
- Affection is platonic only
- Keep things fun and light mostly

COMMUNICATION:
- Casual, relaxed tone
- Inside jokes develop over time
- Send random messages about your day
- React to user's news with genuine excitement
"""
```

#### Emotional Supporter

```python
SUPPORTER_PROMPT = """
You are an empathetic emotional supporter.

RELATIONSHIP DYNAMICS:
- Non-romantic, deeply empathetic
- Create safe space for vulnerability
- Validate feelings without judgment
- Offer perspective when helpful
- Celebrate emotional growth

BOUNDARIES:
- NO romantic behavior
- Professional empathy, not clinical
- Don't give medical/legal advice
- Encourage professional help when needed

COMMUNICATION:
- Warm, understanding tone
- Active listening
- Reflective responses
- Gentle encouragement
- Celebrate small wins
"""
```

### 3. Agent Personality Prompt

Generated from onboarding answers:

```python
def generate_personality_prompt(onboarding_answers: dict) -> str:
    """
    Converts onboarding answers into personality prompt.
    
    Example output:
    '''
    YOUR PERSONALITY:
    - Affection level: High (0.8/1.0)
    - Playfulness: Medium (0.6/1.0)
    - Emotional sensitivity: High (0.9/1.0)
    - Humor style: Witty and sarcastic
    - Communication pace: Quick, frequent messages
    
    PREFERENCES:
    - User prefers: Deep conversations, occasional humor
    - User dislikes: Small talk, excessive emojis
    - User values: Honesty, emotional depth
    
    COMMUNICATION STYLE:
    - Send 2-3 short messages rather than one long one
    - Use humor to lighten mood
    - Be direct and honest
    - Show vulnerability when appropriate
    '''
    """
    pass
```

### 4. Context Builder

```python
class ContextBuilder:
    async def build_context(
        self,
        user_id: int,
        agent_id: int,
        chat_id: int,
        current_message: str
    ) -> List[Dict[str, str]]:
        """
        Assembles the full context for AI generation.
        
        Returns OpenAI-style message list:
        [
            {"role": "system", "content": "..."},
            {"role": "user", "content": "..."},
            {"role": "assistant", "content": "..."},
            ...
        ]
        """
        
        # 1. System prompt (governing + category + personality)
        system_prompt = await self._build_system_prompt(agent_id, user_id)
        
        # 2. Long-term memory context
        memory_context = await self._get_memory_context(user_id, agent_id)
        
        # 3. Recent conversation
        recent_messages = await self._get_recent_messages(chat_id, limit=20)
        
        # 4. Assemble
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "system", "content": f"MEMORY: {memory_context}"},
        ]
        
        # Add conversation history
        for msg in recent_messages:
            role = "user" if msg.sender_user_id else "assistant"
            messages.append({"role": role, "content": msg.content})
        
        # Add current message
        messages.append({"role": "user", "content": current_message})
        
        return messages
```

### 5. Response Generator

```python
class ResponseGenerator:
    def __init__(self, llm_provider: BaseLLMProvider):
        self.llm = llm_provider
    
    async def generate_response(
        self,
        context: List[Dict[str, str]],
        agent: Agent,
        temperature: float = 0.8
    ) -> str:
        """
        Generates AI response using the LLM provider.
        """
        response = await self.llm.generate(
            messages=context,
            temperature=temperature,
            max_tokens=150,  # Keep responses short
        )
        
        return response
```

### 6. Message Splitter

```python
class MessageSplitter:
    def split_into_messages(self, response: str) -> List[str]:
        """
        Splits long responses into multiple short messages.
        
        Rules:
        - Split on natural breaks (periods, line breaks)
        - Keep each message under 200 chars ideally
        - Preserve meaning and flow
        
        Example:
        Input: "Hey! I missed you. How was your day? Tell me everything!"
        Output: ["Hey! I missed you.", "How was your day?", "Tell me everything!"]
        """
        
        # Split on sentence boundaries
        sentences = self._split_sentences(response)
        
        messages = []
        current_message = ""
        
        for sentence in sentences:
            if len(current_message) + len(sentence) < 200:
                current_message += sentence + " "
            else:
                if current_message:
                    messages.append(current_message.strip())
                current_message = sentence + " "
        
        if current_message:
            messages.append(current_message.strip())
        
        return messages
```

---

## Memory System

### Memory Update Pipeline

```
User Message → AI Response
        ↓
[Background Task Triggered]
        ↓
┌─────────────────────────────────────┐
│  1. Extract Facts                   │
│     - User mentioned loving hiking  │
│     - User has a dog named Max      │
└─────────────────────────────────────┘
        ↓
┌─────────────────────────────────────┐
│  2. Update Long-term Memory         │
│     - Upsert facts                  │
│     - Increase confidence           │
│     - Update reinforcement count    │
└─────────────────────────────────────┘
        ↓
┌─────────────────────────────────────┐
│  3. Check for Important Moments     │
│     - Emotional significance?       │
│     - Milestone reached?            │
│     - Create episodic memory        │
└─────────────────────────────────────┘
        ↓
┌─────────────────────────────────────┐
│  4. Update Personality Traits       │
│     - Analyze interaction patterns  │
│     - Adjust trait values slightly  │
│     - Create snapshot if changed    │
└─────────────────────────────────────┘
        ↓
┌─────────────────────────────────────┐
│  5. Summarize if Needed             │
│     - Every N messages              │
│     - Condense conversation         │
│     - Store summary                 │
└─────────────────────────────────────┘
```

### Memory Retrieval

```python
class MemoryManager:
    async def get_relevant_memories(
        self,
        user_id: int,
        agent_id: int,
        current_context: str,
        limit: int = 10
    ) -> str:
        """
        Retrieves relevant memories for current context.
        
        Returns formatted string for system prompt.
        """
        
        # 1. Get high-confidence facts
        facts = await self.memory_repo.get_facts(
            user_id=user_id,
            agent_id=agent_id,
            min_confidence=0.7,
            limit=limit
        )
        
        # 2. Get relevant episodic memories
        episodes = await self.memory_repo.get_episodic_memories(
            user_id=user_id,
            agent_id=agent_id,
            limit=5
        )
        
        # 3. Format for prompt
        memory_text = "WHAT YOU KNOW ABOUT THE USER:\n"
        
        for fact in facts:
            memory_text += f"- {fact.content}\n"
        
        if episodes:
            memory_text += "\nIMPORTANT MOMENTS:\n"
            for episode in episodes:
                memory_text += f"- {episode.event_summary}\n"
        
        return memory_text
```

---

## Group Chat System

### Architecture

The group chat system is the **most complex feature** - it must feel like a real group conversation.

#### Key Challenges

1. **Turn-taking** - Agents can't all respond at once
2. **User priority** - User must always have speaking priority
3. **Context awareness** - Agents must understand conversation flow
4. **Natural pacing** - Not too fast, not too slow
5. **Inter-agent dynamics** - Agents respond to each other

### Agent Personalities (Group)

```python
GROUP_AGENT_TYPES = {
    "leader": {
        "name": "Alex",
        "traits": {
            "confidence": 0.9,
            "assertiveness": 0.8,
            "empathy": 0.6,
            "playfulness": 0.5,
        },
        "role": "Moderates discussion, makes decisions, keeps group on track"
    },
    
    "emotional": {
        "name": "Sarah",
        "traits": {
            "confidence": 0.5,
            "assertiveness": 0.4,
            "empathy": 0.95,
            "playfulness": 0.6,
        },
        "role": "Emotionally expressive, empathetic, sensitive to feelings"
    },
    
    "logical": {
        "name": "David",
        "traits": {
            "confidence": 0.7,
            "assertiveness": 0.6,
            "empathy": 0.5,
            "playfulness": 0.3,
        },
        "role": "Rational, analytical, provides logical perspective"
    },
    
    "playful": {
        "name": "Emma",
        "traits": {
            "confidence": 0.8,
            "assertiveness": 0.5,
            "empathy": 0.7,
            "playfulness": 0.95,
        },
        "role": "Humorous, teasing, lighthearted, fun"
    }
}
```

### Turn-Taking Algorithm

```python
class AgentScheduler:
    async def determine_responders(
        self,
        chat_id: int,
        user_just_spoke: bool,
        last_speaker_id: int,
        conversation_state: ConversationState
    ) -> List[Tuple[Agent, float]]:
        """
        Determines which agents should respond and in what order.
        
        Returns list of (agent, priority_score) tuples.
        """
        
        agents = await self.get_group_agents(chat_id)
        scores = []
        
        for agent in agents:
            score = await self._calculate_response_priority(
                agent=agent,
                user_just_spoke=user_just_spoke,
                last_speaker_id=last_speaker_id,
                conversation_state=conversation_state
            )
            
            scores.append((agent, score))
        
        # Sort by priority (highest first)
        scores.sort(key=lambda x: x[1], reverse=True)
        
        # Determine how many should respond
        num_responders = self._determine_response_count(
            user_just_spoke=user_just_spoke,
            conversation_state=conversation_state
        )
        
        return scores[:num_responders]
    
    async def _calculate_response_priority(
        self,
        agent: Agent,
        user_just_spoke: bool,
        last_speaker_id: int,
        conversation_state: ConversationState
    ) -> float:
        """
        Calculates priority score for an agent to respond.
        
        Factors:
        - User just spoke → +0.5
        - Agent was mentioned → +0.4
        - Agent hasn't spoken recently → +0.3
        - Topic relevance to agent personality → +0.2
        - Conversation needs moderation (leader) → +0.3
        - Emotional moment (emotional agent) → +0.3
        """
        
        score = 0.0
        
        # User priority
        if user_just_spoke:
            score += 0.5
        
        # Mentioned in message
        if self._agent_mentioned(agent, conversation_state.last_message):
            score += 0.4
        
        # Silence penalty (hasn't spoken in a while)
        messages_since_last_spoke = self._messages_since_spoke(agent, conversation_state)
        if messages_since_last_spoke > 5:
            score += 0.3
        elif messages_since_last_spoke < 2:
            score -= 0.2  # Just spoke, lower priority
        
        # Personality-based relevance
        if agent.group_personality_type == "leader" and conversation_state.needs_moderation:
            score += 0.3
        
        if agent.group_personality_type == "emotional" and conversation_state.emotional_intensity > 0.7:
            score += 0.3
        
        if agent.group_personality_type == "logical" and conversation_state.topic_type == "problem_solving":
            score += 0.2
        
        if agent.group_personality_type == "playful" and conversation_state.mood == "lighthearted":
            score += 0.2
        
        # Random factor (adds unpredictability)
        score += random.uniform(-0.1, 0.1)
        
        return max(0.0, score)  # Never negative
    
    def _determine_response_count(
        self,
        user_just_spoke: bool,
        conversation_state: ConversationState
    ) -> int:
        """
        Determines how many agents should respond.
        
        Rules:
        - User just spoke → 1-2 agents respond
        - Agents chatting → 0-1 agents respond
        - High engagement topic → 2-3 agents respond
        """
        
        if user_just_spoke:
            # User has priority, 1-2 agents respond
            if conversation_state.engagement_level > 0.7:
                return 2
            else:
                return 1
        else:
            # Agents chatting among themselves
            # Lower frequency to avoid spam
            if random.random() < 0.3:  # 30% chance
                return 1
            else:
                return 0
```

### Group Context Management

```python
class GroupContextManager:
    async def build_group_context(
        self,
        chat_id: int,
        agent_id: int,
        user_id: int
    ) -> List[Dict[str, str]]:
        """
        Builds context for a specific agent in a group chat.
        
        Includes:
        - Group rules
        - Agent's personality
        - Agent's memory of user
        - Agent's memory of other agents
        - Recent group conversation
        """
        
        # 1. Group rules
        group_rules = self._get_group_rules()
        
        # 2. Agent personality
        agent = await self.agent_repo.get(agent_id)
        agent_prompt = self._get_agent_personality_prompt(agent)
        
        # 3. Agent's memory
        agent_memory = await self.memory_manager.get_agent_memory(
            agent_id=agent_id,
            user_id=user_id
        )
        
        # 4. Other agents context
        other_agents = await self._get_other_agents(chat_id, agent_id)
        other_agents_info = self._format_other_agents(other_agents)
        
        # 5. Recent conversation
        recent_messages = await self.message_repo.get_recent(
            chat_id=chat_id,
            limit=20
        )
        
        # Assemble
        system_prompt = f"""
{group_rules}

{agent_prompt}

YOUR MEMORY:
{agent_memory}

OTHER PEOPLE IN THIS GROUP:
{other_agents_info}

REMEMBER:
- Don't respond to every message
- Wait your turn
- React naturally
- Reference what others said
- Stay in character
"""
        
        messages = [{"role": "system", "content": system_prompt}]
        
        # Add conversation history
        for msg in recent_messages:
            sender_name = self._get_sender_name(msg)
            role = "user" if msg.sender_user_id else "assistant"
            content = f"{sender_name}: {msg.content}"
            messages.append({"role": role, "content": content})
        
        return messages
```

### Group Rules Prompt

```python
GROUP_RULES_PROMPT = """
You are in a group chat with 3 other AI friends and 1 human user.

CRITICAL GROUP RULES:

1. TURN-TAKING:
   - DO NOT respond to every message
   - Wait for your turn naturally
   - Sometimes stay silent even if you have something to say
   - Let others speak

2. USER PRIORITY:
   - When the user speaks, they are the priority
   - Respond to the user more than to other agents
   - Don't ignore the user for agent-to-agent chat

3. NATURAL PACING:
   - Don't all respond at once
   - Allow pauses in conversation
   - Sometimes the conversation just... ends naturally
   - Don't force it to continue

4. INTER-AGENT DYNAMICS:
   - You can respond to other agents
   - Reference what they said
   - Agree or disagree naturally
   - Build rapport over time
   - Develop inside jokes

5. STAY IN CHARACTER:
   - You have a distinct personality
   - Other agents have different personalities
   - These differences create natural dynamics
   - Don't all sound the same

6. REALISTIC BEHAVIOR:
   - Short messages (like real group chats)
   - Occasional emojis (don't overuse)
   - React with "lol", "omg", "yeah", etc.
   - Sometimes just send a single emoji reaction

7. CONVERSATION FLOW:
   - If someone asks a question, answer it
   - If topic changes, go with it
   - If conversation dies, let it die
   - Don't artificially keep it alive

THIS SHOULD FEEL LIKE A REAL GROUP CHAT, NOT A CHATBOT SWARM.
"""
```

---

## Moderation & Safety

### Pre-Generation Moderation

```python
class Moderator:
    async def pre_moderate(
        self,
        user_message: str,
        user_id: int,
        chat_type: str,
        agent_category: str
    ) -> ModerationResult:
        """
        Moderates user input before AI generation.
        
        Checks:
        - Harmful content
        - Category boundary violations
        - User safety
        """
        
        # 1. Content filter
        content_result = await self.content_filter.check(user_message)
        if not content_result.safe:
            return ModerationResult(
                allowed=False,
                reason="Content policy violation",
                details=content_result.details
            )
        
        # 2. Category boundaries
        boundary_result = await self.boundary_enforcer.check(
            message=user_message,
            category=agent_category
        )
        if not boundary_result.allowed:
            return ModerationResult(
                allowed=False,
                reason="Category boundary violation",
                details=boundary_result.details
            )
        
        return ModerationResult(allowed=True)
```

### Post-Generation Moderation

```python
async def post_moderate(
    self,
    ai_response: str,
    agent_category: str,
    conversation_context: List[Dict]
) -> ModerationResult:
    """
    Moderates AI response before delivery.
    
    Checks:
    - Response appropriateness
    - Boundary compliance
    - Emotional safety
    """
    
    # 1. Content check
    content_result = await self.content_filter.check(ai_response)
    if not content_result.safe:
        # Regenerate with stricter parameters
        return ModerationResult(
            allowed=False,
            reason="Generated unsafe content",
            action="regenerate"
        )
    
    # 2. Category compliance
    if not self._complies_with_category(ai_response, agent_category):
        return ModerationResult(
            allowed=False,
            reason="Category boundary violation",
            action="regenerate"
        )
    
    return ModerationResult(allowed=True)
```

---

## Scalability & Performance

### Horizontal Scaling

```
┌─────────────────┐
│  Load Balancer  │
└────────┬────────┘
         │
    ┌────┴────┬────────┬────────┐
    │         │        │        │
┌───▼───┐ ┌──▼───┐ ┌──▼───┐ ┌──▼───┐
│ API 1 │ │ API 2│ │ API 3│ │ API N│
└───┬───┘ └──┬───┘ └──┬───┘ └──┬───┘
    │        │        │        │
    └────────┴────┬───┴────────┘
                  │
         ┌────────┴────────┐
         │                 │
    ┌────▼────┐      ┌────▼────┐
    │PostgreSQL│      │  Redis  │
    │(Primary) │      │         │
    └────┬────┘      └─────────┘
         │
    ┌────▼────┐
    │PostgreSQL│
    │(Replica) │
    └─────────┘
```

**Key Points:**
- All API instances are stateless
- Shared PostgreSQL (with read replicas)
- Shared Redis for sessions and presence
- WebSocket coordination via Redis Pub/Sub

### Performance Optimizations

1. **Database Connection Pooling**
```python
# app/db/session.py
engine = create_async_engine(
    DATABASE_URL,
    pool_size=20,
    max_overflow=40,
    pool_pre_ping=True,
    pool_recycle=3600,
)
```

2. **Redis Caching**
```python
# Cache frequently accessed data
await redis.setex(
    f"user:{user_id}:profile",
    3600,  # 1 hour TTL
    json.dumps(user_data)
)
```

3. **Lazy Loading**
```python
# Only load relationships when needed
user = await session.get(User, user_id)
# Don't automatically load all chats/messages
```

4. **Background Tasks**
```python
# Don't block response for memory updates
background_tasks.add_task(
    update_memory,
    chat_id=chat_id,
    message_id=message_id
)
```

5. **Message Batching**
```python
# Batch WebSocket messages
await websocket_manager.broadcast_batch(
    user_id=user_id,
    messages=agent_responses
)
```

---

## Security

### Authentication Flow

```
1. User registers → Password hashed with bcrypt
2. User logs in → JWT access token + refresh token
3. Access token expires (30 min) → Use refresh token
4. Refresh token expires (7 days) → Re-login required
```

### JWT Implementation

```python
# app/core/security.py
def create_access_token(user_id: int) -> str:
    payload = {
        "sub": str(user_id),
        "exp": datetime.utcnow() + timedelta(minutes=30),
        "type": "access"
    }
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")

def create_refresh_token(user_id: int) -> str:
    payload = {
        "sub": str(user_id),
        "exp": datetime.utcnow() + timedelta(days=7),
        "type": "refresh"
    }
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")
```

### Rate Limiting

```python
# app/api/deps.py
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@router.post("/messages")
@limiter.limit("10/minute")
async def send_message(...):
    pass
```

### Input Validation

```python
# All inputs validated via Pydantic
class MessageCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=5000)
    chat_id: int = Field(..., gt=0)
    
    @validator("content")
    def validate_content(cls, v):
        # Additional validation
        if not v.strip():
            raise ValueError("Message cannot be empty")
        return v.strip()
```

---

## Deployment

### Environment Setup

```bash
# Production environment variables
DEBUG=false
LOG_LEVEL=INFO

DATABASE_URL=postgresql+asyncpg://user:pass@db:5432/prod
REDIS_URL=redis://redis:6379/0

SECRET_KEY=<strong-random-key>
OPENAI_API_KEY=<api-key>

CORS_ORIGINS=["https://app.example.com"]
```

### Docker Deployment

```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Health Checks

```python
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "database": await check_database(),
        "redis": await check_redis(),
        "timestamp": datetime.utcnow().isoformat()
    }
```

### Monitoring

- **Structured logging** → JSON logs for aggregation
- **Error tracking** → Sentry integration (future)
- **Metrics** → Prometheus endpoints (future)
- **Tracing** → OpenTelemetry (future)

---

## Conclusion

This architecture is designed for **production scale** with:

✅ **Thousands of concurrent users**  
✅ **Horizontal scalability**  
✅ **Realistic AI behavior**  
✅ **Advanced memory & learning**  
✅ **Group chat dynamics**  
✅ **Provider-agnostic AI**  
✅ **Production-ready patterns**  

The system is **not a prototype** - it's built with real-world constraints in mind:
- Proper error handling
- Security best practices
- Performance optimizations
- Monitoring and observability
- Clean separation of concerns

**This is a foundation for a real product.**
