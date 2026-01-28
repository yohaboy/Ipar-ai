import { create } from 'zustand';
import { Message, Chat, Agent, ChatParticipant } from '../api/chat';

interface ChatState {
    // Data Lists
    chats: Chat[];
    myAgents: Agent[];
    messages: Message[];

    // Active Selection
    activeChatId: number | null;
    activeChatParticipants: ChatParticipant[];
    activeAgentPresence: { [agentId: number]: { is_online: boolean, status_text: string } };

    // UI State
    typingEntities: Set<number>; // IDs of agents/users typing in the active chat
    typingByChat: { [chatId: number]: boolean };
    loading: boolean;

    // Actions
    setChats: (chats: Chat[]) => void;
    setMyAgents: (agents: Agent[]) => void;
    setMessages: (messages: Message[]) => void;
    addMessage: (message: Message) => void;
    syncMessages: (newMessages: Message[]) => void;
    setActiveChatId: (chatId: number | null) => void;
    setActiveChatParticipants: (participants: ChatParticipant[]) => void;
    updateAgentPresence: (agentId: number, presence: { is_online: boolean, status_text: string }) => void;
    setEntityTyping: (entityId: number, isTyping: boolean) => void;
    setTypingForChat: (chatId: number, isTyping: boolean) => void;
    setLoading: (loading: boolean) => void;
    clearSession: () => void;
}

export const useChatStore = create<ChatState>((set) => ({
    chats: [],
    myAgents: [],
    messages: [],
    activeChatId: null,
    activeChatParticipants: [],
    activeAgentPresence: {},
    typingEntities: new Set<number>(),
    typingByChat: {},
    loading: false,

    setChats: (chats) => set({ chats }),
    setMyAgents: (myAgents) => set({ myAgents }),

    setMessages: (messages) => set({ messages }),

    addMessage: (message) => set((state) => {
        if (state.messages.some(m => m.id === message.id)) return state;
        const newMessages = [...state.messages, message].sort((a, b) =>
            new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime()
        );
        return { messages: newMessages };
    }),

    syncMessages: (history) => set((state) => {
        const messageMap = new Map();
        history.forEach(m => messageMap.set(m.id, m));
        state.messages.forEach(m => {
            if (!messageMap.has(m.id)) {
                messageMap.set(m.id, m);
            }
        });
        const merged = Array.from(messageMap.values()).sort((a, b) =>
            new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime()
        );
        return { messages: merged };
    }),

    setActiveChatId: (activeChatId) => set({
        activeChatId,
        messages: [],
        typingEntities: new Set(),
        activeChatParticipants: []
    }),

    setActiveChatParticipants: (activeChatParticipants) => set({ activeChatParticipants }),

    updateAgentPresence: (agentId, presence) => set((state) => ({
        activeAgentPresence: { ...state.activeAgentPresence, [agentId]: presence }
    })),

    setEntityTyping: (entityId, isTyping) => set((state) => {
        const next = new Set(state.typingEntities);
        if (isTyping) next.add(entityId);
        else next.delete(entityId);
        return { typingEntities: next };
    }),

    setTypingForChat: (chatId, isTyping) => set((state) => ({
        typingByChat: { ...state.typingByChat, [chatId]: isTyping }
    })),

    setLoading: (loading) => set({ loading }),

    clearSession: () => set({
        messages: [],
        activeChatId: null,
        activeChatParticipants: [],
        chats: [],
        myAgents: []
    }),
}));
