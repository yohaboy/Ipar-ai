/**
 * Redesigned Auth API for the new architecture.
 */
import api from './chat';

export interface LoginData {
    email: string;
    password: string;
}

export interface RegisterData {
    email: string;
    password: string;
    age: number;
    selected_agent_id: number;
}

export interface TokenResponse {
    access_token: string;
    token_type: string;
}

export const authApi = {
    login: (data: LoginData) => api.post<TokenResponse>('/auth/login', data),
    register: (data: RegisterData) => api.post<TokenResponse>('/auth/register', data),
    getMe: () => api.get('/auth/me'),
};
