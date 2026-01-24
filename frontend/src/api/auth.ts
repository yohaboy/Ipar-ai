/**
 * Authentication API calls
 */
import { apiClient } from './client';

export interface RegisterData {
    email: string;
    password: string;
    age: number;
    ai_gender: 'male' | 'female';
    ai_name: string;
    ai_age: number;
}

export interface LoginData {
    email: string;
    password: string;
}

export interface TokenResponse {
    access_token: string;
    token_type: string;
}

export const authApi = {
    register: async (data: RegisterData): Promise<TokenResponse> => {
        const response = await apiClient.post<TokenResponse>('/auth/register', data);
        return response.data;
    },

    login: async (data: LoginData): Promise<TokenResponse> => {
        const response = await apiClient.post<TokenResponse>('/auth/login', data);
        return response.data;
    },

    getCurrentUser: async () => {
        const response = await apiClient.get('/auth/me');
        return response.data;
    },
};
