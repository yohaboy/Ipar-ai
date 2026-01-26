/**
 * Redesigned Chat & Agent state management for the new architecture.
 */
import { create } from 'zustand';
import { Message, Chat, Agent } from '../api/chat';

interface ChatState {
    // Data Lists
    chats: Chat[];
    myAgents: Agent[];
    messages: Message[];

    // Active Selection
    activeChatId: number | null;
    activeAgentPresence: { [agentId: number]: { is_online: boolean, status_text: string } };

    // UI State
    isTyping: boolean;
    loading: boolean;

    // Actions
    setChats: (chats: Chat[]) => void;
    setMyAgents: (agents: Agent[]) => void;
    setMessages: (messages: Message[]) => void;
    addMessage: (message: Message) => void;
    setActiveChatId: (chatId: number | null) => void;
    updateAgentPresence: (agentId: number, presence: { is_online: boolean, status_text: string }) => void;
    setTyping: (isTyping: boolean) => void;
    setLoading: (loading: boolean) => void;
    clearSession: () => void;
}

export const useChatStore = create<ChatState>((set) => ({
    chats: [],
    myAgents: [],
    messages: [],
    activeChatId: null,
    activeAgentPresence: {},
    isTyping: false,
    loading: false,

    setChats: (chats) => set({ chats }),
    setMyAgents: (myAgents) => set({ myAgents }),
    setMessages: (messages) => set({ messages }),

    addMessage: (message) => set((state) => {
        // Only add if not already present (prevents duplicates from WS + API)
        if (state.messages.some(m => m.id === message.id)) return state;
        return { messages: [...state.messages, message] };
    }),

    setActiveChatId: (activeChatId) => set({ activeChatId, messages: [] }),

    updateAgentPresence: (agentId, presence) => set((state) => ({
        activeAgentPresence: { ...state.activeAgentPresence, [agentId]: presence }
    })),

    setTyping: (isTyping) => set({ isTyping }),
    setLoading: (loading) => set({ loading }),

    clearSession: () => set({
        messages: [],
        activeChatId: null,
        chats: [],
        myAgents: []
    }),
}));
