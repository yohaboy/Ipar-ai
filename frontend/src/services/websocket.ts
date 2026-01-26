/**
 * Real-time WebSocket connection for messages and presence indicators.
 */
import { useChatStore } from '../store/chatStore';

class WebSocketService {
    private socket: WebSocket | null = null;

    connect(token: string) {
        if (this.socket) return;

        const wsUrl = import.meta.env.VITE_WS_BASE_URL || 'ws://localhost:8000/api/v1/ws';
        this.socket = new WebSocket(`${wsUrl}?token=${token}`);

        this.socket.onmessage = (event) => {
            const message = JSON.parse(event.data);
            this.handleMessage(message);
        };

        this.socket.onclose = () => {
            console.log('WS Disconnected. Reconnecting...');
            this.socket = null;
            setTimeout(() => this.connect(token), 3000);
        };
    }

    private handleMessage(msg: any) {
        const store = useChatStore.getState();

        switch (msg.type) {
            case 'message':
                // Check if this belongs to our active chat
                if (msg.data.chat_id === store.activeChatId) {
                    store.addMessage(msg.data);
                }
                // Also update the chat list timestamp
                const updatedChats = store.chats.map(c =>
                    c.id === msg.data.chat_id ? { ...c, last_message_at: msg.data.timestamp } : c
                );
                store.setChats(updatedChats);
                break;

            case 'subscribed':
                console.log(`Subscribed to chat ${msg.data.chat_id}`);
                break;

            case 'typing':
                if (msg.data.chat_id === store.activeChatId) {
                    store.setTyping(msg.data.is_typing);
                }
                break;
        }
    }

    subscribe(chatId: number) {
        if (this.socket?.readyState === WebSocket.OPEN) {
            this.socket.send(JSON.stringify({ action: 'subscribe', chat_id: chatId }));
        }
    }

    disconnect() {
        if (this.socket) {
            this.socket.close();
            this.socket = null;
        }
    }
}

export const wsService = new WebSocketService();
