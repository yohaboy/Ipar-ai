import React, { useState, useEffect, useRef } from 'react';

/**
 * Simple React Chat Component for Testing WebSocket Chat System
 * 
 * Features:
 * - WebSocket connection with authentication
 * - Real-time message display
 * - Presence indicators
 * - Typing indicators
 * - Message pagination
 */

interface Message {
    id: number;
    chat_id: number;
    content: string;
    sender_type: string;
    sender_name: string;
    timestamp: string;
}

interface PresenceUpdate {
    clone_id: number;
    is_online: boolean;
    last_seen: string;
}

const ChatComponent: React.FC = () => {
    const [token, setToken] = useState<string>('');
    const [chatId, setChatId] = useState<number>(1);
    const [messages, setMessages] = useState<Message[]>([]);
    const [newMessage, setNewMessage] = useState<string>('');
    const [isConnected, setIsConnected] = useState<boolean>(false);
    const [presenceStatus, setPresenceStatus] = useState<Map<number, PresenceUpdate>>(new Map());
    const [isTyping, setIsTyping] = useState<boolean>(false);

    const wsRef = useRef<WebSocket | null>(null);
    const typingTimeoutRef = useRef<NodeJS.Timeout | null>(null);

    // WebSocket connection
    useEffect(() => {
        if (!token) return;

        const ws = new WebSocket(`ws://localhost:8000/api/v1/ws?token=${token}`);
        wsRef.current = ws;

        ws.onopen = () => {
            console.log('WebSocket connected');
            setIsConnected(true);

            // Subscribe to chat
            ws.send(JSON.stringify({
                action: 'subscribe',
                chat_id: chatId
            }));
        };

        ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            console.log('WebSocket message:', data);

            switch (data.type) {
                case 'message':
                    // Add new message to list
                    setMessages(prev => [...prev, data.data]);
                    break;

                case 'presence':
                    // Update presence status
                    setPresenceStatus(prev => {
                        const newMap = new Map(prev);
                        newMap.set(data.data.clone_id, data.data);
                        return newMap;
                    });
                    break;

                case 'typing':
                    // Show typing indicator
                    if (data.data.chat_id === chatId) {
                        setIsTyping(data.data.is_typing);
                    }
                    break;

                case 'connected':
                    console.log('Connection confirmed:', data.data);
                    break;

                case 'error':
                    console.error('WebSocket error:', data.data);
                    break;
            }
        };

        ws.onerror = (error) => {
            console.error('WebSocket error:', error);
        };

        ws.onclose = () => {
            console.log('WebSocket disconnected');
            setIsConnected(false);
        };

        return () => {
            ws.close();
        };
    }, [token, chatId]);

    // Fetch initial messages
    useEffect(() => {
        if (!token || !chatId) return;

        const fetchMessages = async () => {
            try {
                const response = await fetch(
                    `http://localhost:8000/api/v1/chats/${chatId}/messages?page=1&page_size=50`,
                    {
                        headers: {
                            'Authorization': `Bearer ${token}`
                        }
                    }
                );

                if (response.ok) {
                    const data = await response.json();
                    setMessages(data.messages);
                }
            } catch (error) {
                console.error('Error fetching messages:', error);
            }
        };

        fetchMessages();
    }, [token, chatId]);

    // Send message
    const handleSendMessage = async () => {
        if (!newMessage.trim() || !token) return;

        try {
            const response = await fetch(
                `http://localhost:8000/api/v1/chats/${chatId}/messages`,
                {
                    method: 'POST',
                    headers: {
                        'Authorization': `Bearer ${token}`,
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        content: newMessage
                    })
                }
            );

            if (response.ok) {
                setNewMessage('');
                // Message will be added via WebSocket
            }
        } catch (error) {
            console.error('Error sending message:', error);
        }
    };

    // Handle typing indicator
    const handleTyping = () => {
        if (!wsRef.current || !isConnected) return;

        // Send typing indicator
        wsRef.current.send(JSON.stringify({
            action: 'typing',
            chat_id: chatId,
            data: { is_typing: true }
        }));

        // Clear previous timeout
        if (typingTimeoutRef.current) {
            clearTimeout(typingTimeoutRef.current);
        }

        // Stop typing after 2 seconds
        typingTimeoutRef.current = setTimeout(() => {
            if (wsRef.current && isConnected) {
                wsRef.current.send(JSON.stringify({
                    action: 'typing',
                    chat_id: chatId,
                    data: { is_typing: false }
                }));
            }
        }, 2000);
    };

    // Format timestamp
    const formatTime = (timestamp: string) => {
        const date = new Date(timestamp);
        return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    };

    // Format last seen
    const formatLastSeen = (lastSeen: string) => {
        const date = new Date(lastSeen);
        const now = new Date();
        const diffMs = now.getTime() - date.getTime();
        const diffMins = Math.floor(diffMs / 60000);

        if (diffMins < 1) return 'just now';
        if (diffMins < 60) return `${diffMins} minutes ago`;

        const diffHours = Math.floor(diffMins / 60);
        if (diffHours < 24) return `${diffHours} hours ago`;

        return date.toLocaleDateString();
    };

    return (
        <div style={{ maxWidth: '800px', margin: '0 auto', padding: '20px' }}>
            <h1>Chat System Test</h1>

            {/* Connection Setup */}
            <div style={{ marginBottom: '20px', padding: '15px', background: '#f5f5f5', borderRadius: '8px' }}>
                <h3>Connection Setup</h3>
                <div style={{ marginBottom: '10px' }}>
                    <label>
                        JWT Token:
                        <input
                            type="text"
                            value={token}
                            onChange={(e) => setToken(e.target.value)}
                            placeholder="Paste your JWT token here"
                            style={{ width: '100%', padding: '8px', marginTop: '5px' }}
                        />
                    </label>
                </div>
                <div>
                    <label>
                        Chat ID:
                        <input
                            type="number"
                            value={chatId}
                            onChange={(e) => setChatId(Number(e.target.value))}
                            style={{ width: '100px', padding: '8px', marginTop: '5px', marginLeft: '10px' }}
                        />
                    </label>
                </div>
                <div style={{ marginTop: '10px' }}>
                    Status: <span style={{ color: isConnected ? 'green' : 'red' }}>
                        {isConnected ? '● Connected' : '○ Disconnected'}
                    </span>
                </div>
            </div>

            {/* Presence Status */}
            {presenceStatus.size > 0 && (
                <div style={{ marginBottom: '20px', padding: '15px', background: '#e3f2fd', borderRadius: '8px' }}>
                    <h3>AI Clone Presence</h3>
                    {Array.from(presenceStatus.values()).map((presence) => (
                        <div key={presence.clone_id} style={{ marginBottom: '5px' }}>
                            Clone {presence.clone_id}:
                            <span style={{ color: presence.is_online ? 'green' : 'gray', marginLeft: '10px' }}>
                                {presence.is_online ? '● Online' : `○ Last seen ${formatLastSeen(presence.last_seen)}`}
                            </span>
                        </div>
                    ))}
                </div>
            )}

            {/* Messages */}
            <div style={{
                height: '400px',
                overflowY: 'auto',
                border: '1px solid #ddd',
                borderRadius: '8px',
                padding: '15px',
                marginBottom: '20px',
                background: '#fff'
            }}>
                {messages.length === 0 ? (
                    <p style={{ textAlign: 'center', color: '#999' }}>No messages yet</p>
                ) : (
                    messages.map((msg) => (
                        <div
                            key={msg.id}
                            style={{
                                marginBottom: '15px',
                                padding: '10px',
                                background: msg.sender_type === 'user' ? '#e3f2fd' : '#f5f5f5',
                                borderRadius: '8px',
                                maxWidth: '70%',
                                marginLeft: msg.sender_type === 'user' ? 'auto' : '0'
                            }}
                        >
                            <div style={{ fontWeight: 'bold', marginBottom: '5px', fontSize: '0.9em' }}>
                                {msg.sender_name}
                                {msg.sender_type === 'ai_clone' && ' 🤖'}
                            </div>
                            <div>{msg.content}</div>
                            <div style={{ fontSize: '0.8em', color: '#666', marginTop: '5px', textAlign: 'right' }}>
                                {formatTime(msg.timestamp)}
                            </div>
                        </div>
                    ))
                )}

                {isTyping && (
                    <div style={{ color: '#666', fontStyle: 'italic', fontSize: '0.9em' }}>
                        Someone is typing...
                    </div>
                )}
            </div>

            {/* Message Input */}
            <div style={{ display: 'flex', gap: '10px' }}>
                <input
                    type="text"
                    value={newMessage}
                    onChange={(e) => {
                        setNewMessage(e.target.value);
                        handleTyping();
                    }}
                    onKeyPress={(e) => {
                        if (e.key === 'Enter') {
                            handleSendMessage();
                        }
                    }}
                    placeholder="Type a message..."
                    disabled={!isConnected}
                    style={{
                        flex: 1,
                        padding: '12px',
                        borderRadius: '8px',
                        border: '1px solid #ddd'
                    }}
                />
                <button
                    onClick={handleSendMessage}
                    disabled={!isConnected || !newMessage.trim()}
                    style={{
                        padding: '12px 24px',
                        background: isConnected ? '#2196F3' : '#ccc',
                        color: 'white',
                        border: 'none',
                        borderRadius: '8px',
                        cursor: isConnected ? 'pointer' : 'not-allowed'
                    }}
                >
                    Send
                </button>
            </div>

            {/* Instructions */}
            <div style={{ marginTop: '30px', padding: '15px', background: '#fff3cd', borderRadius: '8px' }}>
                <h3>Testing Instructions</h3>
                <ol>
                    <li>Login via API and copy your JWT token</li>
                    <li>Paste the token in the "JWT Token" field above</li>
                    <li>Enter a chat ID (create a chat first via API)</li>
                    <li>Once connected, you can send messages and see real-time updates</li>
                    <li>Test presence by updating clone status via API</li>
                </ol>

                <h4 style={{ marginTop: '15px' }}>API Endpoints for Testing:</h4>
                <pre style={{ background: '#f5f5f5', padding: '10px', borderRadius: '4px', fontSize: '0.85em' }}>
                    {`# Login
POST http://localhost:8000/api/v1/auth/login
Body: {"email": "test@example.com", "password": "password123"}

# Create chat
POST http://localhost:8000/api/v1/chats
Headers: Authorization: Bearer <TOKEN>
Body: {"chat_type": "direct", "participant_clone_ids": [1]}

# Update clone presence
PATCH http://localhost:8000/api/v1/agents/clones/1/presence
Headers: Authorization: Bearer <TOKEN>
Body: {"is_online": false}`}
                </pre>
            </div>
        </div>
    );
};

export default ChatComponent;
