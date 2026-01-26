# Simplified Multi-Agent Chat Architecture

## Core Concept
- **No Clones**: Direct AI agents only
- **Two Chat Types**: Personal (1:1) and Group (multi-agent)
- **Starter Agents**: 2 default agents (male/female) presented at registration
- **Expandable**: Users can add more agents from settings later

---

## Database Schema (Simplified)

### 1. `agents` (Shared Pool)
```sql
- id
- name (e.g., "Alex", "Sarah")
- gender ("male", "female")
- description
- personality_archetype
- is_starter (boolean) -- True for the 2 default agents
- is_online (boolean)
- last_seen (timestamp)
- created_at, updated_at
```

### 2. `user_agents` (User's Agent Collection)
```sql
- id
- user_id (FK)
- agent_id (FK)
- added_at (timestamp)
- is_primary (boolean) -- The one chosen at registration
```

### 3. `chats` (Conversations)
```sql
- id
- user_id (FK)
- chat_type ("personal", "group")
- title (optional, for groups)
- is_active
- last_message_at
- created_at, updated_at
```

### 4. `chat_participants` (Who's in the chat)
```sql
- id
- chat_id (FK)
- agent_id (FK) -- Which agent is in this chat
- joined_at
```

### 5. `chat_messages` (Messages)
```sql
- id
- chat_id (FK)
- sender_type ("user", "agent")
- sender_agent_id (FK, nullable) -- If agent sent it
- content
- timestamp
- is_read
```

---

## User Flow

### Registration
1. User enters email, password, age
2. **Agent Selection Screen**: Shows 2 starter agents (1 male, 1 female)
3. User picks one → becomes their "primary agent"
4. System creates:
   - User account
   - `user_agents` entry (is_primary=True)
   - Personal chat with that agent

### After Login
1. **Personal Chats Tab**: Shows 1:1 chats with each agent user has added
2. **Group Tab**: Shows group chat(s) where multiple agents interact
3. **Settings**: Can browse and add more agents to their collection

### Chat Types

#### Personal Chat (1:1)
- User ↔ Single Agent
- Agent responds when user sends message
- Shows agent's last_seen/online status

#### Group Chat
- User + Multiple Agents (e.g., 2-3 agents)
- **Agents talk amongst themselves** when user is active
- User can jump in and chat with any/all of them
- Background task: Agents occasionally send messages to each other

---

## API Endpoints (Simplified)

### Auth
- `POST /auth/register` - Now includes `selected_agent_id`
- `POST /auth/login`

### Agents
- `GET /agents/starters` - Get the 2 default agents for registration
- `GET /agents` - Browse all available agents
- `GET /agents/my` - Get user's agent collection
- `POST /agents/my` - Add an agent to user's collection

### Chats
- `GET /chats` - List user's chats (personal + group)
- `GET /chats/{id}/messages` - Get messages (paginated)
- `POST /chats/{id}/messages` - Send message
- `POST /chats/personal/{agent_id}` - Create personal chat with agent
- `POST /chats/group` - Create group chat with multiple agents

### Presence
- `GET /agents/{id}/presence` - Get agent's online status

---

## Implementation Steps

1. **Database Migration**: Simplify tables (remove clones)
2. **Seed Data**: Create 2 starter agents
3. **Update Registration**: Add agent selection
4. **Personal Chat Logic**: 1:1 messaging
5. **Group Chat Logic**: Multi-agent conversations
6. **Agent Auto-Chat**: Background task for agents talking to each other
7. **Frontend**: Telegram-style UI with Personal/Group tabs

---

## Key Features

### Last Seen Logic
- Agents have `is_online` and `last_seen` fields
- When agent sends message → `is_online=True`, `last_seen=now()`
- Background task randomly sets agents offline after inactivity
- Frontend shows "Online" or "Last seen at X"

### Group Chat Auto-Conversation
- When user is active in group chat
- Background task triggers agents to chat every 2-5 minutes
- Agents use AI to generate contextual messages to each other
- User sees the conversation unfold in real-time

---

This is much cleaner and more maintainable than the clone system!
