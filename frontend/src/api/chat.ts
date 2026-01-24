/**
 * Chat API calls
 */
import { apiClient } from './client';

export interface Message {
    id: number;
    sender: 'user' | 'ai';
    content: string;
    timestamp: string;
}

export interface ChatResponse {
    user_message: Message;
    ai_message: Message;
}

export interface ChatHistoryResponse {
    messages: Message[];
    total: number;
    page: number;
    page_size: number;
}

export const chatApi = {
    sendMessage: async (content: string): Promise<ChatResponse> => {
        const response = await apiClient.post<ChatResponse>('/chat/message', { content });
        return response.data;
    },

    getHistory: async (page: number = 1, pageSize: number = 50): Promise<ChatHistoryResponse> => {
        const response = await apiClient.get<ChatHistoryResponse>('/chat/history', {
            params: { page, page_size: pageSize },
        });
        return response.data;
    },
};
