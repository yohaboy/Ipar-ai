/**
 * Real-time WebSocket connection for messages, presence indicators, and state sync.
 */
import { useChatStore } from '../store/chatStore';

class WebSocketService {
    private socket: WebSocket | null = null;
    private reconnectAttempts = 0;
    private maxReconnectAttempts = 5;
    private token: string | null = null;
    private subscriptionQueue: Set<number> = new Set();

    connect(token: string) {
        if (this.socket && this.token === token && (this.socket.readyState === WebSocket.OPEN || this.socket.readyState === WebSocket.CONNECTING)) {
            return;
        }
        this.token = token;

        const wsUrl = import.meta.env.VITE_WS_BASE_URL || 'ws://localhost:8000/api/v1/ws';
        this.socket = new WebSocket(`${wsUrl}?token=${token}`);

        this.socket.onopen = () => {
            console.log('WS Connected');
            this.reconnectAttempts = 0;

            // Process subscription queue
            this.subscriptionQueue.forEach(chatId => {
                this.sendSubscribe(chatId);
            });

            // Subscribe to active chat if exists and not already in queue
            const activeChatId = useChatStore.getState().activeChatId;
            if (activeChatId) {
                this.subscribe(activeChatId);
            }
        };

        this.socket.onmessage = (event) => {
            try {
                const message = JSON.parse(event.data);
                console.debug('WS Message Received:', message);
                this.handleMessage(message);
            } catch (err) {
                console.error('Failed to parse WS message', err);
            }
        };

        this.socket.onclose = (event) => {
            console.log(`WS Disconnected (code: ${event.code}). Reconnecting...`);
            this.socket = null;
            if (this.token && this.reconnectAttempts < this.maxReconnectAttempts) {
                this.reconnectAttempts++;
                setTimeout(() => {
                    if (this.token) this.connect(this.token);
                }, 3000 * this.reconnectAttempts);
            }
        };

        this.socket.onerror = (err) => {
            console.error('WS Error', err);
        };
    }

    private handleMessage(msg: any) {
        const store = useChatStore.getState();

        switch (msg.type) {
            case 'message':
            case 'offline_message':
                // Check if this belongs to our active chat
                if (msg.data.chat_id === store.activeChatId) {
                    store.addMessage(msg.data);
                }
                // Update the chat list timestamp
                const updatedChats = store.chats.map(c =>
                    c.id === msg.data.chat_id
                        ? { ...c, last_message_at: msg.data.timestamp }
                        : c
                );
                // Re-sort chats by last message time
                updatedChats.sort((a, b) => new Date(b.last_message_at).getTime() - new Date(a.last_message_at).getTime());
                store.setChats(updatedChats);
                break;

            case 'presence':
                if (msg.data.agent_id) {
                    store.updateAgentPresence(msg.data.agent_id, {
                        is_online: msg.data.is_online,
                        status_text: msg.data.is_online ? 'Online' : 'Offline',
                    });
                }
                break;

            case 'typing':
                if (msg.data.chat_id === store.activeChatId) {
                    const entityId = msg.data.agent_id || msg.data.user_id;
                    if (entityId) {
                        store.setEntityTyping(entityId, msg.data.is_typing);
                    }
                }
                break;


            case 'subscribed':
                console.log(`Successfully subscribed to chat ${msg.data.chat_id}`);
                this.subscriptionQueue.delete(msg.data.chat_id);
                break;

            case 'error':
                console.error('WS Application Error:', msg.data.message);
                break;
        }
    }

    subscribe(chatId: number) {
        if (this.socket?.readyState === WebSocket.OPEN) {
            this.sendSubscribe(chatId);
        } else {
            this.subscriptionQueue.add(chatId);
        }
    }

    private sendSubscribe(chatId: number) {
        if (this.socket?.readyState === WebSocket.OPEN) {
            this.socket.send(JSON.stringify({ action: 'subscribe', chat_id: chatId }));
        }
    }

    unsubscribe(chatId: number) {
        this.subscriptionQueue.delete(chatId);
        if (this.socket?.readyState === WebSocket.OPEN) {
            this.socket.send(JSON.stringify({ action: 'unsubscribe', chat_id: chatId }));
        }
    }

    sendTyping(chatId: number, isTyping: boolean) {
        if (this.socket?.readyState === WebSocket.OPEN) {
            this.socket.send(JSON.stringify({
                action: 'typing',
                chat_id: chatId,
                data: { is_typing: isTyping }
            }));
        }
    }

    ping() {
        if (this.socket?.readyState === WebSocket.OPEN) {
            this.socket.send(JSON.stringify({ action: 'ping' }));
        }
    }

    disconnect() {
        this.token = null;
        if (this.socket) {
            this.socket.onclose = null; // Prevent reconnection
            this.socket.close();
            this.socket = null;
        }
        this.subscriptionQueue.clear();
    }
}

export const wsService = new WebSocketService();
