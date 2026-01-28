# 📡 API Documentation - Telegram-Like Group Chat

## Base URL
```
http://localhost:8000/api/v1
```

## Authentication

All endpoints (except `/auth/register` and `/auth/login`) require JWT authentication.

### Headers
```
Authorization: Bearer <JWT_TOKEN>
```

---

## 🔐 Authentication Endpoints

### Register User
```http
POST /auth/register
```

**Request Body:**
```json
{
  "username": "john_doe",
  "email": "john@example.com",
  "password": "SecurePass123!",
  "date_of_birth": "1990-01-15"
}
```

**Response:** `201 Created`
```json
{
  "id": 1,
  "username": "john_doe",
  "email": "john@example.com",
  "is_active": true,
  "created_at": "2026-01-28T04:00:00Z"
}
```

### Login
```http
POST /auth/login
```

**Request Body:**
```json
{
  "username": "john_doe",
  "password": "SecurePass123!"
}
```

**Response:** `200 OK`
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "username": "john_doe",
    "email": "john@example.com"
  }
}
```

---

## 👥 Chat Endpoints

### List All Chats
```http
GET /chats
```

**Response:** `200 OK`
```json
[
  {
    "id": 1,
    "chat_type": "personal",
    "title": "Chat with Alice",
    "is_active": true,
    "last_message_at": "2026-01-28T04:00:00Z",
    "participant_count": 1,
    "unread_count": 3
  },
  {
    "id": 2,
    "chat_type": "group",
    "title": "Team Discussion",
    "is_active": true,
    "last_message_at": "2026-01-28T03:55:00Z",
    "participant_count": 5,
    "unread_count": 12
  }
]
```

### Get Chat Details
```http
GET /chats/{chat_id}
```

**Response:** `200 OK`
```json
{
  "id": 2,
  "chat_type": "group",
  "title": "Team Discussion",
  "description": "Our awesome team chat",
  "is_active": true,
  "last_message_at": "2026-01-28T03:55:00Z",
  "participants": [
    {
      "id": 1,
      "chat_id": 2,
      "participant_type": "agent",
      "agent_id": 5,
      "name": "Alice",
      "role": "admin",
      "is_online": true,
      "last_seen": "2026-01-28T04:00:00Z",
      "joined_at": "2026-01-20T10:00:00Z"
    },
    {
      "id": 2,
      "chat_id": 2,
      "participant_type": "agent",
      "agent_id": 6,
      "name": "Bob",
      "role": "member",
      "is_online": false,
      "last_seen": "2026-01-28T02:30:00Z",
      "joined_at": "2026-01-20T10:00:00Z"
    }
  ],
  "online_count": 1,
  "unread_count": 12
}
```

### Create Personal Chat
```http
POST /chats/personal/{agent_id}
```

**Response:** `200 OK`
```json
{
  "id": 3,
  "chat_type": "personal",
  "title": "Chat with Charlie",
  "is_active": true,
  "last_message_at": "2026-01-28T04:00:00Z",
  "participant_count": 1
}
```

### Create Group Chat
```http
POST /chats/group
```

**Request Body:**
```json
{
  "title": "Project Team",
  "description": "Discussion about the new project",
  "agent_ids": [5, 6, 7]
}
```

**Response:** `201 Created`
```json
{
  "id": 4,
  "chat_type": "group",
  "title": "Project Team",
  "is_active": true,
  "last_message_at": "2026-01-28T04:00:00Z",
  "participant_count": 3
}
```

### Add Participant to Group
```http
POST /chats/{chat_id}/participants
```

**Request Body:**
```json
{
  "participant_type": "agent",
  "participant_id": 8,
  "role": "member"
}
```

**Response:** `201 Created`

### Remove Participant
```http
DELETE /chats/{chat_id}/participants/{participant_id}
```

**Response:** `204 No Content`

### Update Participant Role
```http
PATCH /chats/{chat_id}/participants/{participant_id}/role
```

**Request Body:**
```json
{
  "role": "admin"
}
```

**Response:** `200 OK`

---

## 💬 Message Endpoints

### Get Messages (Paginated)
```http
GET /chats/{chat_id}/messages?limit=50&offset=0
```

**Query Parameters:**
- `limit` (optional): Number of messages to return (default: 50, max: 100)
- `offset` (optional): Number of messages to skip (default: 0)
- `before_id` (optional): Get messages before this message ID
- `after_id` (optional): Get messages after this message ID

**Response:** `200 OK`
```json
{
  "messages": [
    {
      "id": 789,
      "chat_id": 2,
      "sender_type": "user",
      "sender_name": "You",
      "sender_user_id": 1,
      "content": "Hello everyone!",
      "timestamp": "2026-01-28T04:00:00Z",
      "edited_at": null,
      "is_deleted": false,
      "reply_to_id": null,
      "replied_to_content": null,
      "reply_count": 2,
      "delivery_status": "read",
      "delivered_count": 3,
      "read_count": 2,
      "mentions": ["@Alice", "@Bob"]
    },
    {
      "id": 790,
      "chat_id": 2,
      "sender_type": "agent",
      "sender_name": "Alice",
      "sender_agent_id": 5,
      "content": "Hi! How can I help?",
      "timestamp": "2026-01-28T04:00:05Z",
      "edited_at": null,
      "is_deleted": false,
      "reply_to_id": 789,
      "replied_to_content": "Hello everyone!",
      "reply_count": 0,
      "delivery_status": "delivered",
      "delivered_count": 1,
      "read_count": 0,
      "mentions": []
    }
  ],
  "total": 156,
  "has_more": true
}
```

### Send Message
```http
POST /chats/{chat_id}/messages
```

**Request Body:**
```json
{
  "content": "This is my message @Alice",
  "reply_to_id": 789
}
```

**Response:** `201 Created`
```json
{
  "id": 791,
  "chat_id": 2,
  "sender_type": "user",
  "sender_name": "You",
  "content": "This is my message @Alice",
  "timestamp": "2026-01-28T04:01:00Z",
  "reply_to_id": 789,
  "replied_to_content": "Hello everyone!",
  "delivery_status": "sent",
  "mentions": ["@Alice"]
}
```

### Edit Message
```http
PATCH /chats/{chat_id}/messages/{message_id}
```

**Request Body:**
```json
{
  "content": "Updated message content"
}
```

**Response:** `200 OK`

### Delete Message
```http
DELETE /chats/{chat_id}/messages/{message_id}
```

**Response:** `204 No Content`

### Get Message Thread
```http
GET /chats/{chat_id}/messages/{message_id}/thread
```

**Response:** `200 OK`
```json
{
  "parent_message": {
    "id": 789,
    "content": "Original message",
    "sender_name": "You",
    "timestamp": "2026-01-28T04:00:00Z"
  },
  "replies": [
    {
      "id": 790,
      "content": "First reply",
      "sender_name": "Alice",
      "timestamp": "2026-01-28T04:00:05Z"
    },
    {
      "id": 791,
      "content": "Second reply",
      "sender_name": "Bob",
      "timestamp": "2026-01-28T04:00:10Z"
    }
  ],
  "total_replies": 2
}
```

### Mark Messages as Read
```http
POST /chats/{chat_id}/messages/read
```

**Request Body:**
```json
{
  "message_ids": [789, 790, 791]
}
```

**Response:** `200 OK`
```json
{
  "marked_count": 3
}
```

### Get Message Receipts
```http
GET /chats/{chat_id}/messages/{message_id}/receipts
```

**Response:** `200 OK`
```json
{
  "message_id": 789,
  "total_recipients": 3,
  "delivered_count": 3,
  "read_count": 2,
  "receipts": [
    {
      "participant_id": 5,
      "participant_type": "agent",
      "participant_name": "Alice",
      "delivered_at": "2026-01-28T04:00:01Z",
      "read_at": "2026-01-28T04:00:05Z"
    },
    {
      "participant_id": 6,
      "participant_type": "agent",
      "participant_name": "Bob",
      "delivered_at": "2026-01-28T04:00:01Z",
      "read_at": "2026-01-28T04:00:10Z"
    },
    {
      "participant_id": 7,
      "participant_type": "agent",
      "participant_name": "Charlie",
      "delivered_at": "2026-01-28T04:00:01Z",
      "read_at": null
    }
  ]
}
```

---

## 🤖 Agent Endpoints

### List Available Agents
```http
GET /agents
```

**Response:** `200 OK`
```json
[
  {
    "id": 5,
    "name": "Alice",
    "gender": "female",
    "personality_traits": {
      "friendly": 0.9,
      "helpful": 0.95,
      "professional": 0.8
    },
    "is_online": true,
    "last_seen": "2026-01-28T04:00:00Z"
  }
]
```

### Get Agent Details
```http
GET /agents/{agent_id}
```

**Response:** `200 OK`

### Update Agent Presence (Admin)
```http
PATCH /agents/{agent_id}/presence
```

**Request Body:**
```json
{
  "is_online": false
}
```

**Response:** `200 OK`

---

## 🔌 WebSocket API

### Connect
```
WS /ws?token=<JWT_TOKEN>
```

**Connection Established:**
```json
{
  "type": "connected",
  "data": {
    "user_id": 1,
    "instance_id": "api_1"
  }
}
```

### Client → Server Messages

#### Subscribe to Chat
```json
{
  "action": "subscribe",
  "chat_id": 2
}
```

**Response:**
```json
{
  "type": "subscribed",
  "data": {
    "chat_id": 2
  }
}
```

#### Unsubscribe from Chat
```json
{
  "action": "unsubscribe",
  "chat_id": 2
}
```

#### Send Typing Indicator
```json
{
  "action": "typing",
  "chat_id": 2,
  "is_typing": true
}
```

#### Mark Messages as Read
```json
{
  "action": "mark_read",
  "message_ids": [789, 790, 791]
}
```

#### Heartbeat (Keep-Alive)
```json
{
  "action": "heartbeat"
}
```

**Response:**
```json
{
  "type": "pong"
}
```

### Server → Client Messages

#### New Message
```json
{
  "type": "message",
  "data": {
    "id": 792,
    "chat_id": 2,
    "sender_type": "agent",
    "sender_name": "Alice",
    "sender_agent_id": 5,
    "content": "Hello!",
    "timestamp": "2026-01-28T04:00:00Z",
    "reply_to_id": null
  }
}
```

#### Offline Messages (On Reconnect)
```json
{
  "type": "offline_message",
  "data": {
    "id": 793,
    "chat_id": 2,
    "sender_type": "agent",
    "sender_name": "Bob",
    "content": "You missed this!",
    "timestamp": "2026-01-28T03:30:00Z"
  }
}
```

#### Presence Update
```json
{
  "type": "presence",
  "data": {
    "agent_id": 5,
    "is_online": true,
    "last_seen": "2026-01-28T04:00:00Z"
  }
}
```

#### Typing Indicator
```json
{
  "type": "typing",
  "data": {
    "chat_id": 2,
    "sender_name": "Alice",
    "is_typing": true
  }
}
```

#### Read Receipt
```json
{
  "type": "receipt",
  "data": {
    "message_id": 789,
    "status": "read",
    "participant": "Alice"
  }
}
```

#### Error
```json
{
  "type": "error",
  "data": {
    "code": "UNAUTHORIZED",
    "message": "Not a member of this chat"
  }
}
```

---

## 📊 Health & Monitoring

### Health Check
```http
GET /health
```

**Response:** `200 OK`
```json
{
  "status": "healthy",
  "service": "Telegram-Like Chat",
  "timestamp": "2026-01-28T04:00:00Z",
  "database": "connected",
  "redis": "connected"
}
```

### Metrics (Prometheus)
```http
GET /metrics
```

**Response:** Prometheus format metrics

---

## 🚨 Error Responses

### 400 Bad Request
```json
{
  "detail": "Invalid request parameters"
}
```

### 401 Unauthorized
```json
{
  "detail": "Could not validate credentials"
}
```

### 403 Forbidden
```json
{
  "detail": "Not authorized to access this resource"
}
```

### 404 Not Found
```json
{
  "detail": "Chat not found"
}
```

### 422 Validation Error
```json
{
  "detail": [
    {
      "loc": ["body", "content"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```

### 429 Too Many Requests
```json
{
  "detail": "Rate limit exceeded. Try again later."
}
```

### 500 Internal Server Error
```json
{
  "detail": "Internal server error"
}
```

---

## 📝 Rate Limits

- **Default**: 60 requests per minute per user
- **WebSocket**: No rate limit on messages (handled by application logic)
- **Authentication**: 5 login attempts per minute

**Rate Limit Headers:**
```
X-RateLimit-Limit: 60
X-RateLimit-Remaining: 45
X-RateLimit-Reset: 1706414400
```

---

## 🔍 Filtering & Pagination

### Message Pagination Strategies

#### Offset-Based (Simple)
```http
GET /chats/2/messages?limit=50&offset=100
```

#### Cursor-Based (Recommended for real-time)
```http
GET /chats/2/messages?limit=50&before_id=789
GET /chats/2/messages?limit=50&after_id=789
```

#### Time-Based
```http
GET /chats/2/messages?limit=50&before=2026-01-28T04:00:00Z
```

---

## 🎯 Best Practices

1. **Use WebSocket for real-time**: Subscribe to chats via WebSocket for instant updates
2. **Paginate messages**: Load messages in chunks (50-100 at a time)
3. **Mark as read**: Send read receipts when user views messages
4. **Handle offline messages**: Process offline messages on reconnect
5. **Heartbeat**: Send heartbeat every 30 seconds to keep connection alive
6. **Error handling**: Implement exponential backoff for retries
7. **Token refresh**: Refresh JWT before expiration (7 days default)

---

## 📚 Examples

### Complete Chat Flow (JavaScript)

```javascript
// 1. Login
const loginResponse = await fetch('http://localhost:8000/api/v1/auth/login', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ username: 'john_doe', password: 'pass123' })
});
const { access_token } = await loginResponse.json();

// 2. Connect WebSocket
const ws = new WebSocket(`ws://localhost:8000/api/v1/ws?token=${access_token}`);

ws.onopen = () => {
  // Subscribe to chat
  ws.send(JSON.stringify({ action: 'subscribe', chat_id: 2 }));
};

ws.onmessage = (event) => {
  const message = JSON.parse(event.data);
  
  if (message.type === 'message') {
    console.log('New message:', message.data);
    displayMessage(message.data);
  } else if (message.type === 'typing') {
    showTypingIndicator(message.data);
  }
};

// 3. Send message via REST
async function sendMessage(content) {
  const response = await fetch('http://localhost:8000/api/v1/chats/2/messages', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${access_token}`
    },
    body: JSON.stringify({ content })
  });
  return await response.json();
}

// 4. Send typing indicator
function onTyping(isTyping) {
  ws.send(JSON.stringify({
    action: 'typing',
    chat_id: 2,
    is_typing: isTyping
  }));
}
```

---

**For interactive API testing, visit:** `http://localhost:8000/docs` (Swagger UI)
