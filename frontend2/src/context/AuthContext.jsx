import React, { createContext, useContext, useState, useEffect } from 'react';
import apiClient from '../api/client';

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
    const [user, setUser] = useState(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const initAuth = async () => {
            const token = localStorage.getItem('token');
            if (token) {
                try {
                    const res = await apiClient.get('/auth/me');
                    setUser(res.data);
                } catch (err) {
                    console.error("Auth init failed", err);
                    localStorage.removeItem('token');
                }
            }
            setLoading(false);
        };
        initAuth();
    }, []);

    const login = async (email, password) => {
        const res = await apiClient.post('/auth/login', { email, password });
        localStorage.setItem('token', res.data.access_token);
        const userRes = await apiClient.get('/auth/me');
        setUser(userRes.data);
        return userRes.data;
    };

    const register = async (userData) => {
        const res = await apiClient.post('/auth/register', userData);
        localStorage.setItem('token', res.data.access_token);
        const userRes = await apiClient.get('/auth/me');
        setUser(userRes.data);
        return userRes.data;
    };

    const logout = () => {
        localStorage.removeItem('token');
        setUser(null);
        window.location.href = '/login';
    };

    return (
        <AuthContext.Provider value={{ user, loading, login, register, logout }}>
            {children}
        </AuthContext.Provider>
    );
};

export const useAuth = () => useContext(AuthContext);
