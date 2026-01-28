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
    isTyping: boolean; // For active chat
    typingByChat: { [chatId: number]: boolean };
    loading: boolean;

    // Actions
    setChats: (chats: Chat[]) => void;
    setMyAgents: (agents: Agent[]) => void;
    setMessages: (messages: Message[]) => void;
    addMessage: (message: Message) => void;
    syncMessages: (newMessages: Message[]) => void;
    setActiveChatId: (chatId: number | null) => void;
    updateAgentPresence: (agentId: number, presence: { is_online: boolean, status_text: string }) => void;
    setTyping: (isTyping: boolean) => void;
    setTypingForChat: (chatId: number, isTyping: boolean) => void;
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
    typingByChat: {},
    loading: false,

    setChats: (chats) => set({ chats }),
    setMyAgents: (myAgents) => set({ myAgents }),

    setMessages: (messages) => set({ messages }),

    addMessage: (message) => set((state) => {
        // Prevent duplicates
        if (state.messages.some(m => m.id === message.id)) return state;

        // Add message and sort if needed (WS messages might arrive out of order but timestamp is key)
        const newMessages = [...state.messages, message].sort((a, b) =>
            new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime()
        );

        return { messages: newMessages };
    }),

    syncMessages: (history) => set((state) => {
        // Merge history with existing messages (useful if WS messages arrived during fetch)
        const messageMap = new Map();

        // Add new history
        history.forEach(m => messageMap.set(m.id, m));

        // Add existing messages (WS might have more recent ones)
        state.messages.forEach(m => {
            if (!messageMap.has(m.id)) {
                messageMap.set(m.id, m);
            }
        });

        // Sort by timestamp
        const merged = Array.from(messageMap.values()).sort((a, b) =>
            new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime()
        );

        return { messages: merged };
    }),

    setActiveChatId: (activeChatId) => set({ activeChatId, messages: [] }),

    updateAgentPresence: (agentId, presence) => set((state) => ({
        activeAgentPresence: { ...state.activeAgentPresence, [agentId]: presence }
    })),

    setTyping: (isTyping) => set({ isTyping }),

    setTypingForChat: (chatId, isTyping) => set((state) => ({
        typingByChat: { ...state.typingByChat, [chatId]: isTyping }
    })),

    setLoading: (loading) => set({ loading }),

    clearSession: () => set({
        messages: [],
        activeChatId: null,
        chats: [],
        myAgents: []
    }),
}));
