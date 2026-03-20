# Expo App Build Prompt: AI Chat Companion

## Project Overview
You are building a high-end, premium mobile application using **Expo (React Native)**. The app is an AI Chat Companion that features:
- Registration and Personalized Onboarding
- Real-time AI Messaging (Personal & Group Chats)
- Agent Presence & Personality
- Smooth, modern UI with Tailwind (NativeWind)

## Tech Stack Requirements
- **Framework:** Expo (Managed Workflow)
- **Language:** TypeScript
- **Styling:** NativeWind (Tailwind CSS for React Native)
- **State Management:** TanStack Query (React Query) + Axios
- **Navigation:** Expo Router
- **Icons:** Lucide React Native or FontAwesome
- **Components:** React Native Reanimated (for premium micro-animations)

## Environment Setup
Create a `.env` file in the root:
```env
EXPO_PUBLIC_API_URL=http://YOUR_BACKEND_IP:8000
EXPO_PUBLIC_WS_URL=ws://YOUR_BACKEND_IP:8000
```
*Note: Use your local machine's IP (e.g., 192.168.x.x) instead of localhost for physical device testing.*

## API Integration Guide

### Base Configuration
Initialize an Axios instance with specialized interceptors for JWT:
- Intercept 401 errors to logout/redirect.
- Attach `Authorization: Bearer <token>` to all protected calls.

### 1. Authentication (`/api/auth`)
- **Register:** `POST /api/auth/register`
    - Payload: 
        ```json
        {
          "email": "user@example.com",
          "password": "securepassword123",
          "age": 25,
          "gender": "male", // "male" or "female"
          "selected_agent_id": 1, 
          "agent_name": "Luna",
          "agent_age": 22,
          "agent_category": "romantic" // "romantic", "friend", "supporter"
        }
        ```
- **Login:** `POST /api/auth/login`
    - Payload: `{ "email": "...", "password": "..." }`
    - Response: `{ "access_token": "...", "token_type": "bearer" }`
- **Profile:** `GET /api/auth/me` (Protected)


### 2. Chats (`/api/chats`)
- **List Chats:** `GET /api/chats` (Returns active personal and group chats)
- **Chat Details:** `GET /api/chats/{chat_id}`
- **Fetch Messages:** `GET /api/chats/{chat_id}/messages?limit=50&offset=0`
- **Send Message:** `POST /api/chats/{chat_id}/messages`
    - Payload: `{ content }`

### 3. Agents (`/api/agents`)
- **Templates:** `GET /api/agents/templates` (Used during onboarding/registration choices)
- **Agent Presence:** `GET /api/agents/{agent_id}/presence` (Returns online status text)

### 4. Real-time (WebSockets)
- **Connection:** `ws://${BACKEND_WS_URL}/ws?token=${TOKEN}`
- **Subscription:** Send JSON `{"action": "subscribe", "chat_id": 123}` after connecting.
- **Incoming Messages:** Listen for `{"type": "message", "data": {...}}`.
- **Typing Indicator:** Send `{"action": "typing", "chat_id": 123, "data": {"is_typing": true}}`.

---

## Screen Architecture & UI Logic

> [!IMPORTANT]
> **UI Samples:** [INSERT UI SAMPLE DESCRIPTIONS/IMAGES HERE]
> *Please refer to the provided images for layout, colors, and branding.*

### 1. Welcome & Auth
- **Login Screen:** Minimalist, glassmorphism card for inputs.
- **Registration Flow:** 
    - Screen 1: Email, Password, Age, Gender.
    - Screen 2: Choose Agent Template (Fetch from `/api/agents/templates`).
    - Screen 3: Customize Agent (Name, Age, Category).

### 2. Main Dashboard (Bottom Tabs)
- **Chat List (Home):** 
    - List of active chats with "Active Now" indicators.
    - Last message preview and timestamp.
- **Profile:** User settings and agent management.

### 3. Chat Space
- **Chat Room:** 
    - Dynamic header with agent status (Online/Offline/Typing).
    - Message bubbles with distinct colors (User vs Agent).
    - Real-time updates via WebSocket.
    - Background tasks for sending messages via REST and receiving via WS.

## Implementation Steps for the AI
1. **Scaffold the Project:** Initialize Expo with TypeScript and NativeWind.
2. **Infrastructure:** Setup Axios, React Query, and SecureStore for token management. Create a `.env.example` and `.env` file for API URLs.
3. **Navigation:** Define routes using Expo Router.
4. **Auth Flow:** Implement Login and multi-step Registration with API integration.
5. **Dashboard:** Build the Chat List fetching from `/api/chats`.
6. **Chat Room:** Implement the real-time messaging logic using the WebSocket specifications.
7. **Styling Polish:** Apply the visual designs from the UI samples, ensuring smooth transitions (React Native Reanimated).


---
**Build the app following these instructions. Prioritize a premium "App Store quality" feel.**
