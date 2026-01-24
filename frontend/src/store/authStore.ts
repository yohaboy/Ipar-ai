/**
 * Authentication state management with Zustand
 */
import { create } from 'zustand';

interface AuthState {
    isAuthenticated: boolean;
    token: string | null;
    login: (token: string) => void;
    logout: () => void;
    checkAuth: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
    isAuthenticated: !!localStorage.getItem('access_token'),
    token: localStorage.getItem('access_token'),

    login: (token: string) => {
        localStorage.setItem('access_token', token);
        set({ isAuthenticated: true, token });
    },

    logout: () => {
        localStorage.removeItem('access_token');
        set({ isAuthenticated: false, token: null });
    },

    checkAuth: () => {
        const token = localStorage.getItem('access_token');
        set({ isAuthenticated: !!token, token });
    },
}));
