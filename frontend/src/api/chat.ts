/// <reference types="vite/client" />
/**
 * Redesigned API layer for the Telegram-like backend.
 */
import axios from 'axios';

const api = axios.create({
    baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1',
});

// Add auth token to requests
api.interceptors.request.use((config) => {
    const token = localStorage.getItem('access_token');
    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
});

export interface Agent {
    id: number;
    name: string;
    gender: string;
    description: string;
    age: number;
    personality_archetype?: string;
    is_online: boolean;
    last_seen: string;
}

export interface Chat {
    id: number;
    chat_type: 'personal' | 'group';
    title: string;
    last_message_at: string;
    participant_count: number;
    is_active: boolean;
}

export interface ChatParticipant {
    id: number;
    chat_id: number;
    agent_id: number;
    agent_name: string;
    agent_gender: string;
    is_online: boolean;
    last_seen: string;
}

export interface Message {
    id: number;
    chat_id: number;
    sender_type: 'user' | 'agent';
    sender_name: string;
    sender_agent_id?: number;
    content: string;
    timestamp: string;
    is_read: boolean;
    reply_to_id?: number;
    replied_to_content?: string;
}

export interface ChatMessageListResponse {
    messages: Message[];
    total: number;
    has_more: boolean;
}

export const agentsApi = {
    getStarters: () => api.get<Agent[]>('/agents/starters'),
    getAll: () => api.get<Agent[]>('/agents'),
    getMy: () => api.get<Agent[]>('/agents/my'),
    getDetails: (agentId: number) => api.get<Agent>(`/agents/${agentId}`),
    addToMy: (agentId: number) => api.post<Agent>(`/agents/my?agent_id=${agentId}`),
    getPresence: (agentId: number) => api.get<{ is_online: boolean, status_text: string, last_seen: string }>(`/agents/${agentId}/presence`),
    updatePresence: (agentId: number, isOnline: boolean) => api.patch<{
        agent_id: number,
        is_online: boolean,
        catchup_stats?: {
            messages_reviewed: number,
            responses_generated: number
        }
    }>(`/agents/${agentId}/presence`, null, { params: { is_online: isOnline } }),
};


export const chatsApi = {
    list: () => api.get<Chat[]>('/chats'),
    getDetails: (chatId: number) => api.get<Chat & { participants: ChatParticipant[] }>(`/chats/${chatId}`),
    getMessages: (chatId: number, limit = 50, offset = 0) =>
        api.get<ChatMessageListResponse>(`/chats/${chatId}/messages`, { params: { limit, offset } }),
    sendMessage: (chatId: number, content: string, replyToId?: number) =>
        api.post<Message>(`/chats/${chatId}/messages`, { content, reply_to_id: replyToId }),
    getOrCreatePersonal: (agentId: number) => api.post<Chat>(`/chats/personal/${agentId}`),
    createGroup: (agentIds: number[], title: string) => api.post<Chat>('/chats/group', { agent_ids: agentIds, title }),
};

export default api;

