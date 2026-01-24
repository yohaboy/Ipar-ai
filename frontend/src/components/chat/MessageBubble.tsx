/**
 * Message bubble component
 */
import * as React from 'react';
import { format } from 'date-fns';
import { Message } from '../../api/chat';
import { CheckCheck } from 'lucide-react';

interface MessageBubbleProps {
    message: Message;
}

export const MessageBubble: React.FC<MessageBubbleProps> = ({ message }: MessageBubbleProps) => {
    const isUser = message.sender === 'user';

    return (
        <div className={`flex ${isUser ? 'justify-end' : 'justify-start'} mb-1 group animate-bubble-in`}>
            <div
                className={`max-w-[85%] md:max-w-[450px] lg:max-w-[550px] rounded-2xl px-3 py-1.5 shadow-sm relative transition-all duration-200 ${isUser
                    ? 'bg-telegram-message text-white rounded-br-none'
                    : 'bg-telegram-message-other text-gray-100 rounded-bl-none border border-white/5'
                    }`}
            >
                <div className="relative">
                    <p className="text-[15px] leading-relaxed whitespace-pre-wrap break-words pr-12">
                        {message.content}
                    </p>

                    <div className="absolute right-[-4px] bottom-[-2px] flex items-center gap-1 bg-inherit px-1 py-0.5 rounded-md">
                        <span className={`text-[10px] ${isUser ? 'text-white/60' : 'text-gray-500'}`}>
                            {format(new Date(message.timestamp), 'HH:mm')}
                        </span>
                        {isUser && (
                            <CheckCheck size={14} className="text-white/50" />
                        )}
                    </div>
                </div>

                {/* Bubble tail */}
                <div className={`absolute bottom-0 w-2 h-2 ${isUser
                        ? 'right-[-4px] bg-telegram-message'
                        : 'left-[-4px] bg-telegram-message-other'
                    }`} style={{
                        clipPath: isUser ? 'polygon(0 0, 0% 100%, 100% 100%)' : 'polygon(100% 0, 0 100%, 100% 100%)'
                    }}></div>
            </div>
        </div>
    );
};
