/**
 * Chat page
 */
import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ChatContainer } from '../components/chat/ChatContainer';
import { chatApi } from '../api/chat';
import { profileApi } from '../api/profile';
import { useChatStore } from '../store/chatStore';
import { useProfileStore } from '../store/profileStore';
import { useAuthStore } from '../store/authStore';

export const ChatPage: React.FC = () => {
    const navigate = useNavigate();
    const { setMessages } = useChatStore();
    const { aiProfile, setAIProfile } = useProfileStore();
    const { logout } = useAuthStore();
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const loadData = async () => {
            try {
                // Load AI profile
                const profile = await profileApi.getAIProfile();
                setAIProfile(profile);

                // Load chat history
                const history = await chatApi.getHistory();
                setMessages(history.messages);
            } catch (error) {
                console.error('Failed to load data:', error);
            } finally {
                setLoading(false);
            }
        };

        loadData();
    }, [setMessages, setAIProfile]);

    if (loading) {
        return (
            <div className="min-h-screen bg-gray-900 flex items-center justify-center">
                <div className="text-white text-xl">Loading...</div>
            </div>
        );
    }

    return (
        <div className="relative">
            <div className="absolute top-4 right-4 z-10 flex gap-2">
                <button
                    onClick={() => navigate('/profile')}
                    className="bg-gray-700 hover:bg-gray-600 text-white px-4 py-2 rounded-lg transition-colors"
                >
                    Profile
                </button>
                <button
                    onClick={() => {
                        logout();
                        navigate('/login');
                    }}
                    className="bg-red-600 hover:bg-red-700 text-white px-4 py-2 rounded-lg transition-colors"
                >
                    Logout
                </button>
            </div>
            <ChatContainer aiName={aiProfile?.name || 'AI'} />
        </div>
    );
};
