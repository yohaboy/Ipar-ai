/**
 * Chat state management with Zustand
 */
import { create } from 'zustand';
import { Message } from '../api/chat';

interface ChatState {
    messages: Message[];
    isTyping: boolean;
    setMessages: (messages: Message[]) => void;
    addMessage: (message: Message) => void;
    addMessages: (userMsg: Message, aiMsg: Message) => void;
    setTyping: (isTyping: boolean) => void;
    clearMessages: () => void;
}

export const useChatStore = create<ChatState>((set) => ({
    messages: [],
    isTyping: false,

    setMessages: (messages) => set({ messages }),

    addMessage: (message) =>
        set((state) => ({ messages: [...state.messages, message] })),

    addMessages: (userMsg, aiMsg) =>
        set((state) => ({ messages: [...state.messages, userMsg, aiMsg] })),

    setTyping: (isTyping) => set({ isTyping }),

    clearMessages: () => set({ messages: [] }),
}));
