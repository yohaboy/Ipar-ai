/**
 * Centralized API module.
 * All backend calls go through here — keeps components clean.
 */
import apiClient from './client';

// ── Auth ──────────────────────────────────────────────────────────────────────

export const authApi = {
    login: (email, password) => apiClient.post('/auth/login', { email, password }),
    register: (data) => apiClient.post('/auth/register', data),
    me: () => apiClient.get('/auth/me'),
};

// ── Agents ────────────────────────────────────────────────────────────────────

export const agentsApi = {
    /** All group agents (the seeded personalities: Alex, Sarah, David, Emma) */
    list: () => apiClient.get('/agents'),
    /** Agent templates — same as list but semantically clear */
    templates: () => apiClient.get('/agents/templates'),
    /** Agents owned by current user */
    mine: () => apiClient.get('/agents/my'),
    get: (id) => apiClient.get(`/agents/${id}`),
    presence: (id) => apiClient.get(`/agents/${id}/presence`),
};

// ── Chats ─────────────────────────────────────────────────────────────────────

export const chatsApi = {
    list: () => apiClient.get('/chats'),
    get: (id) => apiClient.get(`/chats/${id}`),
    createGroup: ({ title, agent_ids }) =>
        apiClient.post('/chats/group', { title, agent_ids }),
    messages: (id, limit = 50, offset = 0) =>
        apiClient.get(`/chats/${id}/messages?limit=${limit}&offset=${offset}`),
    sendMessage: (id, content) =>
        apiClient.post(`/chats/${id}/messages`, { content }),
};
