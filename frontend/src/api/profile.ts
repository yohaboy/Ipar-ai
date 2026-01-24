/**
 * Profile and memory API calls
 */
import { apiClient } from './client';

export interface AIProfile {
    id: number;
    gender: string;
    name: string;
    age: number;
    personality_archetype: string;
    humor_style: string;
    affection_level: number;
    playfulness: number;
    emotional_sensitivity: number;
}

export interface UserMemory {
    likes: Record<string, string>;
    dislikes: Record<string, string>;
    traits: Record<string, string>;
    conversation_style: Record<string, string>;
    intimacy_level: number;
    trust_score: number;
    aggression_score: number;
    rejection_risk: number;
    relationship_stage: string;
}

export const profileApi = {
    getAIProfile: async (): Promise<AIProfile> => {
        const response = await apiClient.get<AIProfile>('/ai/profile');
        return response.data;
    },

    getUserMemory: async (): Promise<UserMemory> => {
        const response = await apiClient.get<UserMemory>('/user/memory');
        return response.data;
    },

    getLastSeen: async () => {
        const response = await apiClient.get('/user/last-seen');
        return response.data;
    },
};
