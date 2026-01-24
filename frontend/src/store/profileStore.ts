/**
 * AI Profile state management with Zustand
 */
import { create } from 'zustand';
import { AIProfile, UserMemory } from '../api/profile';

interface ProfileState {
    aiProfile: AIProfile | null;
    userMemory: UserMemory | null;
    setAIProfile: (profile: AIProfile) => void;
    setUserMemory: (memory: UserMemory) => void;
}

export const useProfileStore = create<ProfileState>((set) => ({
    aiProfile: null,
    userMemory: null,

    setAIProfile: (profile) => set({ aiProfile: profile }),

    setUserMemory: (memory) => set({ userMemory: memory }),
}));
