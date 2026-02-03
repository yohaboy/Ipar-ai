# Complete UI Redesign Prompt for AI Companion Chat App

## 🎯 Project Overview
Build a **professional, production-ready social media-style chat application** that feels like a real messaging platform (WhatsApp/Telegram), NOT an AI chatbot interface. The app must integrate seamlessly with the existing FastAPI backend.

---

## 🏗️ Backend Integration Requirements

### API Base URL
```
http://localhost:8000/api/v1
```

### Authentication Flow
1. **Register**: `POST /auth/register`
   - Body: `{ email, password, gender, age }`
   - Returns: `{ access_token, refresh_token, user }`

2. **Login**: `POST /auth/login`
   - Body: `{ email, password }`
   - Returns: `{ access_token, refresh_token, user }`

3. **Refresh Token**: `POST /auth/refresh`
   - Body: `{ refresh_token }`
   - Returns: `{ access_token }`

### WebSocket Connection
```
ws://localhost:8000/api/v1/ws?token={access_token}
```

**WebSocket Message Format:**
```javascript
// Subscribe to chat
{ "action": "subscribe", "chat_id": 1 }

// Unsubscribe from chat
{ "action": "unsubscribe", "chat_id": 1 }

// Typing indicator
{ "action": "typing", "chat_id": 1, "data": { "is_typing": true } }

// Heartbeat
{ "action": "ping" }
```

**WebSocket Events Received:**
```javascript
// New message
{ "type": "message", "data": { id, chat_id, sender_user_id, sender_agent_id, content, created_at, is_read } }

// Typing indicator
{ "type": "typing", "data": { chat_id, user_id, is_typing } }

// Presence update
{ "type": "presence", "data": { agent_id, is_online, last_seen } }

// Agent response
{ "type": "agent_response", "data": { messages: [...] } }
```

### Core API Endpoints

#### Chats
- `GET /chats` - List all chats (personal + group)
- `GET /chats/{chat_id}` - Get chat details with participants
- `POST /chats/group` - Create group chat
  - Body: `{ agent_ids: [1,2,3,4], title: "Group Name" }`
- `GET /chats/{chat_id}/messages?limit=50&offset=0` - Get messages (paginated)
- `POST /chats/{chat_id}/messages` - Send message
  - Body: `{ content: "message text" }`

#### Agents
- `GET /agents` - List all available agents
- `GET /agents/me` - Get user's personal agent
- `GET /agents/{agent_id}` - Get agent details

#### User
- `GET /users/me` - Get current user profile
- `PUT /users/me` - Update user profile

---

## 🎨 Design Requirements

### Overall Design Philosophy
- **Clean, minimal, modern** - Think Telegram/WhatsApp, not ChatGPT
- **Professional social media aesthetic** - Feels like a real messaging app
- **Complete dark/light mode support** - Seamless theme switching
- **Mobile-first responsive design** - Must work perfectly on all screen sizes
- **Smooth animations and transitions** - Premium feel throughout
- **No AI branding or chatbot vibes** - This is a social messaging app

### Color Palette
**Light Mode:**
- Background: `#FFFFFF`, `#F5F5F5`
- Cards/Surfaces: `#FFFFFF` with subtle shadows
- Primary: `#007AFF` (iOS blue) or `#0088CC` (Telegram blue)
- Text: `#000000`, `#666666`, `#999999`
- Borders: `#E5E5E5`

**Dark Mode:**
- Background: `#0E0E0E`, `#1C1C1E`
- Cards/Surfaces: `#2C2C2E`, `#3A3A3C`
- Primary: `#0A84FF` (iOS blue dark) or `#64B5F6`
- Text: `#FFFFFF`, `#EBEBF5`, `#8E8E93`
- Borders: `#38383A`

### Typography
- Font: **Inter** or **SF Pro** (system fonts)
- Sizes: 12px (small), 14px (body), 16px (medium), 18px (large), 24px (heading)
- Weights: 400 (regular), 500 (medium), 600 (semibold), 700 (bold)

---

## 📱 App Structure & Navigation

### Main Navigation (Bottom Tabs - Minimal)
1. **Chats** 🗨️ - Main chat list
2. **Profile** 👤 - User profile and settings

**Settings Access:** Drawer/Sidebar (Telegram-style) - Swipe from left or hamburger menu

### Screen Flow
```
Login/Register → Chat List → Chat Interface
                    ↓
                 Profile → Settings
```

---

## 🖼️ Screen Specifications

### 1. Login Screen
**Design:**
- Clean, centered form
- App logo/name at top
- Email and password inputs with modern styling
- "Login" button (full width, rounded)
- "Don't have an account? Register" link
- Smooth transitions between login/register

**Fields:**
- Email (text input)
- Password (password input with show/hide toggle)

### 2. Registration Screen
**Design:**
- Similar to login but with additional fields
- Progress indicator if multi-step
- Clear validation feedback

**Fields:**
- Email
- Password
- Confirm Password
- Gender (dropdown: Male/Female/Other)
- Age (number input)

### 3. Chat List Screen
**Layout:**
- **Header:**
  - App title/logo (left)
  - Search icon (right)
  - Theme toggle (right)
  - Menu/Settings icon (right)

- **Tabs (Segmented Control):**
  - "Personal" - 1:1 chats with personal agent
  - "Groups" - Group chats with 4 agents

- **Chat Items:**
  - Agent avatar (left) - circular, 48px
  - Chat preview:
    - Agent name(s) (bold, 16px)
    - Last message preview (14px, gray, truncated)
    - Timestamp (12px, gray, right-aligned)
  - Online indicator (green dot on avatar if online)
  - Unread badge (if applicable)
  - Swipe actions: Delete, Archive, Mute

- **Floating Action Button:**
  - "+" button (bottom right)
  - Opens "New Chat" modal
    - Option: "Chat with Personal Agent"
    - Option: "Create Group Chat" (select 4 agents)

**Empty State:**
- Illustration + "No chats yet"
- "Start a conversation" button

### 4. Chat Interface (Personal Chat)
**Header:**
- Back button (left)
- Agent avatar + name (center)
- Online status / Last seen (below name, small text)
  - "Online" (green) or "Last seen 5m ago" (gray)
- Info icon (right) - Opens agent profile modal

**Messages Area:**
- **User messages:**
  - Right-aligned
  - Primary color background
  - White text
  - Rounded corners (more rounded on left)
  - Timestamp below (small, gray)
  - Read receipts (checkmarks)

- **Agent messages:**
  - Left-aligned
  - Light gray background (light mode) / Dark gray (dark mode)
  - Black/white text
  - Rounded corners (more rounded on right)
  - Agent avatar (small, 32px) next to first message in sequence
  - Timestamp below
  - Support for message replies (quoted message above)

- **Message Features:**
  - Long press to reply, copy, delete
  - Reply indicator (quoted message with line)
  - Smooth scroll to bottom
  - "Scroll to bottom" button when scrolled up
  - Typing indicator: "Agent is typing..." with animated dots

**Input Area:**
- Text input (multi-line, auto-expanding)
- Placeholder: "Message..."
- Emoji picker button (left)
- Send button (right, only visible when text entered)
- Smooth animations

### 5. Chat Interface (Group Chat)
**Header:**
- Back button (left)
- Group name + "4 members" (center)
- Info icon (right) - Opens group info modal

**Messages Area:**
- **Same as personal chat BUT:**
  - Agent messages show agent name above message
  - Agent avatar next to each message (or first in sequence)
  - Different agents have different avatar colors/styles
  - Clear visual distinction between agents

- **Group Features:**
  - 4-6 different agents actively participating
  - Each agent has unique avatar and name
  - Messages flow naturally like real group chat
  - Agents can reply to each other
  - Agents can reply to user

- **Typing Indicators:**
  - "Alex is typing..."
  - "Sarah and Mike are typing..."

**Agent Profile on Tap:**
- Tap agent avatar or name → Modal with:
  - Large avatar
  - Name, age, gender
  - Personality description
  - Online status / Last seen
  - "Send Message" button (opens personal chat)

### 6. Profile Screen
**Layout:**
- **User Info Section:**
  - Large avatar (center, 120px)
  - Name
  - Email
  - Age, Gender
  - "Edit Profile" button

- **Personal Agent Section:**
  - "Your AI Companion"
  - Agent card with avatar, name, description
  - "Chat Now" button

- **Quick Actions:**
  - Theme toggle (Dark/Light)
  - Notifications settings
  - Privacy settings
  - Help & Support
  - Logout button (red, bottom)

### 7. Settings Drawer (Telegram-style)
**Access:** Swipe from left or hamburger menu

**Sections:**
- **User Profile** (top)
  - Avatar + Name
  - Phone/Email

- **Settings Items:**
  - 🌙 Dark Mode (toggle)
  - 🔔 Notifications
  - 🔒 Privacy & Security
  - 💬 Chat Settings
  - 📊 Data & Storage
  - ❓ Help & FAQ
  - 📧 Contact Support
  - 🚪 Logout

**Design:**
- Smooth slide-in animation
- Overlay/backdrop when open
- Tap outside to close

### 8. Agent Profile Modal
**Triggered:** Tap agent avatar/name in chat

**Content:**
- Large avatar (top, 150px)
- Name (24px, bold)
- Age, Gender (14px, gray)
- Personality description (16px)
- **Status:**
  - 🟢 Online
  - 🕐 Last seen 5 minutes ago
- **Actions:**
  - "Send Message" button (if not already in chat)
  - "View Chat History" (if exists)
  - Close button

**Design:**
- Modern modal with blur backdrop
- Smooth slide-up animation
- Swipe down to dismiss

---

## 🎭 Key Features to Implement

### Real-time Features
1. **WebSocket Integration:**
   - Connect on app load with JWT token
   - Auto-reconnect on disconnect
   - Subscribe to active chat on open
   - Unsubscribe when leaving chat

2. **Live Updates:**
   - New messages appear instantly
   - Typing indicators in real-time
   - Online/offline status updates
   - Read receipts

3. **Presence System:**
   - Green dot for online agents
   - "Last seen X minutes ago" for offline
   - Updates in real-time via WebSocket

### Message Features
1. **Reply Functionality:**
   - Long press message → Reply option
   - Shows quoted message above new message
   - Tap quoted message to scroll to original

2. **Message Actions:**
   - Long press menu: Reply, Copy, Delete
   - Smooth animations

3. **Multi-message Support:**
   - Agent responses can be split into multiple bubbles
   - Group by `message_group_id` and order by `sequence_number`

### Chat List Features
1. **Separation:**
   - Personal chats tab (1:1 with personal agent)
   - Group chats tab (4 agents + user)
   - Easy toggle between tabs

2. **Chat Previews:**
   - Last message preview
   - Timestamp (smart formatting: "5m", "2h", "Yesterday", "Dec 25")
   - Unread count badge
   - Online status indicator

3. **Search:**
   - Search bar at top
   - Filter chats by name/content

### Group Chat Specifics
1. **Agent Differentiation:**
   - Each agent has unique avatar color/style
   - Name displayed above messages
   - Avatar next to messages
   - Easy to distinguish who's speaking

2. **Group Dynamics:**
   - 4-6 agents can participate
   - Natural conversation flow
   - Agents reply to user and each other
   - Realistic group chat feel

3. **Member List:**
   - Tap group header → See all members
   - Tap member → View profile
   - See online status for each

### Settings & Customization
1. **Theme Toggle:**
   - Seamless dark/light mode switch
   - Persists across sessions
   - Smooth transition animation

2. **Notification Settings:**
   - Enable/disable push notifications
   - Mute specific chats
   - Notification sound preferences

3. **Profile Management:**
   - Edit user info
   - Change avatar
   - Update preferences

---

## 🔧 Technical Implementation

### State Management
- Use React Context or Redux for global state
- Manage:
  - User authentication (token, user data)
  - Active chat
  - WebSocket connection
  - Theme preference
  - Chat list
  - Messages cache

### API Integration
```javascript
// Example API service structure
const API_BASE = 'http://localhost:8000/api/v1';

// Auth
async function login(email, password) {
  const response = await fetch(`${API_BASE}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password })
  });
  return response.json();
}

// Chats
async function getChats(token) {
  const response = await fetch(`${API_BASE}/chats`, {
    headers: { 'Authorization': `Bearer ${token}` }
  });
  return response.json();
}

// Messages
async function sendMessage(token, chatId, content) {
  const response = await fetch(`${API_BASE}/chats/${chatId}/messages`, {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({ content })
  });
  return response.json();
}
```

### WebSocket Integration
```javascript
class WebSocketService {
  constructor() {
    this.ws = null;
    this.listeners = {};
  }

  connect(token) {
    this.ws = new WebSocket(`ws://localhost:8000/api/v1/ws?token=${token}`);
    
    this.ws.onmessage = (event) => {
      const message = JSON.parse(event.data);
      this.handleMessage(message);
    };

    this.ws.onclose = () => {
      // Auto-reconnect logic
      setTimeout(() => this.connect(token), 3000);
    };
  }

  subscribe(chatId) {
    this.send({ action: 'subscribe', chat_id: chatId });
  }

  sendTyping(chatId, isTyping) {
    this.send({ action: 'typing', chat_id: chatId, data: { is_typing: isTyping } });
  }

  send(data) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(data));
    }
  }

  on(eventType, callback) {
    if (!this.listeners[eventType]) {
      this.listeners[eventType] = [];
    }
    this.listeners[eventType].push(callback);
  }

  handleMessage(message) {
    const { type, data } = message;
    if (this.listeners[type]) {
      this.listeners[type].forEach(callback => callback(data));
    }
  }
}
```

### Message Handling
```javascript
// Group messages by message_group_id
function groupMessages(messages) {
  const grouped = {};
  messages.forEach(msg => {
    if (msg.message_group_id) {
      if (!grouped[msg.message_group_id]) {
        grouped[msg.message_group_id] = [];
      }
      grouped[msg.message_group_id].push(msg);
    }
  });
  
  // Sort by sequence_number
  Object.keys(grouped).forEach(groupId => {
    grouped[groupId].sort((a, b) => a.sequence_number - b.sequence_number);
  });
  
  return grouped;
}
```

---

## 🎯 Critical Requirements Checklist

### Must-Have Features
- ✅ Complete authentication flow (login, register, logout)
- ✅ Personal chat (1:1 with personal agent)
- ✅ Group chat (4 agents + user)
- ✅ Real-time messaging via WebSocket
- ✅ Typing indicators
- ✅ Online/offline status (presence)
- ✅ Last seen timestamps
- ✅ Message replies (quoted messages)
- ✅ Agent profile modal (tap avatar to view)
- ✅ Dark/light mode toggle
- ✅ Settings drawer (Telegram-style)
- ✅ Responsive design (mobile-first)
- ✅ Chat list with personal/group tabs
- ✅ Message pagination (load more)
- ✅ Smooth animations throughout

### Design Must-Haves
- ✅ Looks like a real social media app, NOT an AI chatbot
- ✅ Clean, minimal, professional design
- ✅ Perfect dark mode implementation
- ✅ Smooth transitions and animations
- ✅ Agent avatars with online indicators
- ✅ Distinct visual identity for each agent in groups
- ✅ Modern message bubbles with proper alignment
- ✅ Timestamp formatting (smart relative times)
- ✅ Empty states with illustrations
- ✅ Loading states with skeletons

### Backend Integration Must-Haves
- ✅ All API endpoints properly integrated
- ✅ JWT token management (store, refresh, expire)
- ✅ WebSocket connection with auto-reconnect
- ✅ Proper error handling and user feedback
- ✅ Message grouping by `message_group_id`
- ✅ Pagination for message history
- ✅ Chat subscription/unsubscription

---

## 🚀 Implementation Priority

### Phase 1: Core Foundation
1. Authentication screens (login, register)
2. Chat list screen with tabs
3. Basic chat interface (personal)
4. API integration for auth and chats
5. WebSocket connection setup

### Phase 2: Real-time Features
1. Live message updates
2. Typing indicators
3. Presence system (online/offline)
4. Message sending and receiving

### Phase 3: Advanced Features
1. Group chat interface
2. Agent profiles modal
3. Message replies
4. Settings drawer
5. Profile screen

### Phase 4: Polish
1. Dark/light mode
2. Animations and transitions
3. Empty states
4. Loading states
5. Error handling
6. Responsive design refinement

---

## 📝 Additional Notes

### Agent Personalities (for UI context)
The backend has 4 group agent types:
1. **The Leader** - Confident, assertive (use strong colors like blue/purple)
2. **The Emotional One** - Empathetic, warm (use warm colors like pink/orange)
3. **The Logical One** - Rational, calm (use cool colors like teal/gray)
4. **The Playful One** - Fun, energetic (use bright colors like yellow/green)

### Message Formatting
- Support basic text formatting if needed
- Emoji support (native emoji picker)
- Line breaks preserved
- URLs auto-linked

### Performance Considerations
- Virtualized message list for long conversations
- Lazy load messages (pagination)
- Optimize WebSocket message handling
- Cache chat list and messages
- Debounce typing indicators

### Accessibility
- Proper ARIA labels
- Keyboard navigation support
- Screen reader friendly
- High contrast mode support
- Touch targets minimum 44px

---

## 🎨 Design Inspiration
- **Telegram** - Clean, fast, professional
- **WhatsApp** - Familiar, simple, reliable
- **iMessage** - Smooth, modern, polished
- **Discord** - Organized, feature-rich
- **Avoid** - ChatGPT, AI chatbot UIs, robotic interfaces

---

## ✨ Final Notes

This should feel like a **premium social messaging app** where users happen to be chatting with AI agents, NOT an AI chatbot interface. The AI aspect should be invisible in the design - it should just feel like chatting with real people.

Every detail matters:
- Smooth animations
- Perfect spacing
- Consistent design language
- Intuitive interactions
- Professional polish

Make it feel **alive, responsive, and real**. Users should forget they're talking to AI and just enjoy the conversation.
