import * as React from 'react';
import { useState } from 'react';
import { SendHorizontal, Paperclip, Smile } from 'lucide-react';

interface MessageInputProps {
    onSend: (content: string) => void;
    disabled: boolean;
}

export const MessageInput: React.FC<MessageInputProps> = ({ onSend, disabled }: MessageInputProps) => {
    const [message, setMessage] = useState('');

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        if (message.trim() && !disabled) {
            onSend(message);
            setMessage('');
        }
    };

    return (
        <form
            onSubmit={handleSubmit}
            className="p-3 bg-telegram-sidebar/80 backdrop-blur-md border-t border-white/5 flex items-end gap-2"
        >
            <div className="flex items-center gap-1 mb-1">
                <button type="button" className="p-2 text-gray-400 hover:text-white transition-colors">
                    <Paperclip size={24} />
                </button>
            </div>

            <div className="flex-1 bg-telegram-hover rounded-2xl px-4 py-2.5 flex items-center gap-3 border border-white/5 shadow-inner">
                <input
                    type="text"
                    value={message}
                    onChange={(e) => setMessage(e.target.value)}
                    placeholder="Message"
                    disabled={disabled}
                    className="flex-1 bg-transparent border-none text-[15px] text-white focus:ring-0 placeholder-gray-500 p-0"
                />
                <button type="button" className="text-gray-400 hover:text-white transition-colors">
                    <Smile size={24} />
                </button>
            </div>

            <button
                type="submit"
                disabled={disabled || !message.trim()}
                className={`p-3 rounded-full transition-all duration-200 shadow-lg ${message.trim()
                    ? 'bg-telegram-accent text-white scale-100'
                    : 'bg-transparent text-gray-500 scale-90'
                    } disabled:opacity-50`}
            >
                <SendHorizontal size={24} />
            </button>
        </form>
    );
};
