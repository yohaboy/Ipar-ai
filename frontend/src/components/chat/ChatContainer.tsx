/**
 * Main chat container component
 */
import * as React from 'react';
import { useEffect, useRef } from 'react';
import { useChatStore } from '../../store/chatStore';
import { MessageBubble } from './MessageBubble';
import { TypingIndicator } from './TypingIndicator';
import { MessageInput } from './MessageInput';
import { OnlineStatus } from './OnlineStatus';
import { chatApi, Message } from '../../api/chat';

interface ChatContainerProps {
    aiName: string;
}

export const ChatContainer: React.FC<ChatContainerProps> = ({ aiName }: ChatContainerProps) => {
    const { messages, isTyping, addMessages, setTyping } = useChatStore();
    const messagesEndRef = useRef<HTMLDivElement>(null);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    };

    useEffect(() => {
        scrollToBottom();
    }, [messages, isTyping]);

    const handleSendMessage = async (content: string) => {
        setTyping(true);
        try {
            const response = await chatApi.sendMessage(content);
            addMessages(response.user_message, response.ai_message);
        } catch (error) {
            console.error('Failed to send message:', error);
        } finally {
            setTyping(false);
        }
    };

    return (
        <div className="flex flex-col h-screen bg-gray-900">
            <OnlineStatus aiName={aiName} isOnline={true} />

            <div className="flex-1 overflow-y-auto p-4">
                {messages.map((message) => (
                    <MessageBubble key={message.id} message={message} />
                ))}
                {isTyping && <TypingIndicator />}
                <div ref={messagesEndRef} />
            </div>

            <MessageInput onSend={handleSendMessage} disabled={isTyping} />
        </div>
    );
};
