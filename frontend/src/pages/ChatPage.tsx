import * as React from 'react';
import { useEffect, useState } from 'react';
import { Sidebar } from '../components/chat/Sidebar';
import { ChatContainer } from '../components/chat/ChatContainer';
import { chatApi } from '../api/chat';
import { profileApi } from '../api/profile';
import { useChatStore } from '../store/chatStore';
import { useProfileStore } from '../store/profileStore';

export const ChatPage: React.FC = () => {
    const { setMessages } = useChatStore();
    const { aiProfile, setAIProfile } = useProfileStore();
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
            <div className="h-screen w-full bg-telegram-bg flex items-center justify-center">
                <div className="flex flex-col items-center gap-4 animate-pulse">
                    <div className="w-12 h-12 border-4 border-telegram-accent border-t-transparent rounded-full animate-spin"></div>
                    <div className="text-white font-medium">Connecting to Lauren...</div>
                </div>
            </div>
        );
    }

    return (
        <div className="flex h-screen w-full bg-telegram-bg overflow-hidden relative">
            <Sidebar currentChatName={aiProfile?.name || 'Lauren'} />
            <div className="flex-1 h-full shadow-2xl relative z-10 border-l border-white/5">
                <ChatContainer aiName={aiProfile?.name || 'Lauren'} />
            </div>
        </div>
    );
};
