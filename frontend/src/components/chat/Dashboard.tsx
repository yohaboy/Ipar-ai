import { Sidebar } from './Sidebar';
import { ChatContainer } from './ChatContainer';
import { useEffect } from 'react';
import { wsService } from '../../services/websocket';
import { useAuthStore } from '../../store/authStore';
import { useChatStore } from '../../store/chatStore';

export const Dashboard: React.FC = () => {
    const { token } = useAuthStore();
    const { activeChatId } = useChatStore();

    useEffect(() => {
        if (token) {
            // In a real app we'd get user_id from decode token or /me
            // For now passing logic 0, backend uses the token sub anyway
            wsService.connect(token);
        }
        return () => wsService.disconnect();
    }, [token]);

    useEffect(() => {
        if (activeChatId) {
            wsService.subscribe(activeChatId);
        }
    }, [activeChatId]);
    return (
        <div className="flex h-screen w-full bg-telegram-bg text-white overflow-hidden">
            {/* Sidebar */}
            <Sidebar />

            {/* Main Chat Area */}
            <div className="flex-1 h-full relative">
                <ChatContainer />

                {/* Visual Glassmorphism Overlays for Depth */}
                <div className="absolute top-0 right-0 w-32 h-32 bg-blue-500/5 blur-[80px] pointer-events-none"></div>
                <div className="absolute bottom-0 left-0 w-48 h-48 bg-purple-500/5 blur-[100px] pointer-events-none"></div>
            </div>
        </div>
    );
};
