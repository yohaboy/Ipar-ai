import * as React from 'react';
import { useEffect, useRef, useState } from 'react';
import { useChatStore } from '../../store/chatStore';
import { chatsApi } from '../../api/chat';
import { Send, MoreVertical, Phone, Info, Loader2, Sparkles, AlertCircle, Reply, X } from 'lucide-react';

export const ChatContainer: React.FC = () => {
    const {
        activeChatId, messages, setMessages,
        addMessage, chats, activeAgentPresence,
        myAgents
    } = useChatStore();

    const [inputValue, setInputValue] = useState('');
    const [sending, setSending] = useState(false);
    const [replyTo, setReplyTo] = useState<any>(null);
    const messagesEndRef = useRef<HTMLDivElement>(null);

    const activeChat = chats.find(c => c.id === activeChatId);

    // Heuristic for finding agent in personal chat
    const activeAgent = activeChat?.chat_type === 'personal'
        ? myAgents.find(a => activeChat.title.includes(a.name))
        : null;

    const presence = activeAgent ? activeAgentPresence[activeAgent.id] : null;

    const fetchMessages = async () => {
        if (!activeChatId) return;
        try {
            const res = await chatsApi.getMessages(activeChatId);
            setMessages(res.data.messages.reverse());
        } catch (err) {
            console.error('Failed to load messages', err);
        }
    };

    useEffect(() => {
        fetchMessages();
        // Setup polling for messages every 5s if active
        const itv = setInterval(fetchMessages, 5000);
        return () => clearInterval(itv);
    }, [activeChatId]);

    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [messages]);

    const handleSend = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!inputValue.trim() || !activeChatId || sending) return;

        const content = inputValue;
        setInputValue('');
        setSending(true);

        try {
            const res = await chatsApi.sendMessage(activeChatId, content, replyTo?.id);
            addMessage(res.data);
            setReplyTo(null);
        } catch (err) {
            console.error('Failed to send', err);
        } finally {
            setSending(false);
        }
    };

    if (!activeChatId) {
        return (
            <div className="h-full flex flex-col items-center justify-center bg-[#0f172a] text-center p-12 relative overflow-hidden font-['Outfit']">
                <div className="absolute inset-0 bg-[#3390ec]/5 blur-[120px] pointer-events-none"></div>
                <div className="w-24 h-24 bg-blue-600/10 rounded-[40px] flex items-center justify-center mb-8 animate-in zoom-in duration-700">
                    <Sparkles size={48} className="text-blue-500" />
                </div>
                <h2 className="text-4xl font-bold text-white mb-4 animate-in slide-in-from-bottom-2 duration-700 delay-100">Synchronize Intelligence</h2>
                <p className="text-slate-400 max-w-md mx-auto leading-relaxed animate-in slide-in-from-bottom-2 duration-700 delay-200">
                    Select a conversation from the transmission list to Establish a secure bi-directional link.
                </p>
            </div>
        );
    }

    return (
        <div className="h-full flex flex-col bg-[#0f172a] relative font-['Outfit']">
            {/* Background Texture Overlay */}
            <div className="absolute inset-0 opacity-[0.03] pointer-events-none chat-bg"></div>

            {/* Header */}
            <header className="h-[72px] bg-[#18222d]/80 backdrop-blur-xl border-b border-white/5 flex items-center justify-between px-6 shrink-0 relative z-20 shadow-lg">
                <div className="flex items-center gap-4">
                    <div className="w-11 h-11 rounded-[16px] bg-gradient-to-br from-blue-500 to-indigo-600 flex items-center justify-center text-white font-bold text-lg shadow-lg">
                        {activeChat?.title[0]}
                    </div>
                    <div>
                        <h3 className="font-bold text-white tracking-tight">{activeChat?.title}</h3>
                        <p className={`text-[11px] font-bold uppercase tracking-[0.1em] ${presence?.is_online || activeChat?.chat_type === 'group' ? 'text-blue-400' : 'text-slate-500'}`}>
                            {activeChat?.chat_type === 'group'
                                ? `${activeChat.participant_count} Agents • Transmission Active`
                                : (presence?.status_text || 'Secure Transmission')
                            }
                        </p>
                    </div>
                </div>
                <div className="flex items-center gap-2 text-slate-400">
                    <button className="p-2.5 hover:bg-white/5 rounded-xl transition-colors"><Phone size={20} /></button>
                    <button className="p-2.5 hover:bg-white/5 rounded-xl transition-colors"><Info size={20} /></button>
                    <button className="p-2.5 hover:bg-white/5 rounded-xl transition-colors"><MoreVertical size={20} /></button>
                </div>
            </header>

            {/* Messages Area */}
            <main className="flex-1 overflow-y-auto px-6 py-8 relative z-10 custom-scrollbar flex flex-col gap-4">
                {messages.length === 0 && (
                    <div className="flex flex-col items-center justify-center h-full text-center">
                        <div className="bg-white/5 backdrop-blur-lg border border-white/5 rounded-[28px] p-8 max-w-sm">
                            <Info className="text-blue-500 mx-auto mb-4" size={32} />
                            <p className="text-slate-300 font-medium">Encryption Active. Start the conversation with your agent.</p>
                        </div>
                    </div>
                )}
                {messages.map((msg) => {
                    const isMe = msg.sender_type === 'user';
                    return (
                        <div key={msg.id} className={`flex ${isMe ? 'justify-end' : 'justify-start'} animate-fade-in animate-slide-in-bottom group/msg`}>
                            <div className={`max-w-[75%] rounded-[30px] px-6 py-4 shadow-xl relative ${isMe
                                ? 'bg-blue-600 text-white rounded-tr-none'
                                : 'bg-[#18222d] text-slate-200 border border-white/5 rounded-tl-none'
                                }`}>

                                {/* Reply Indicator Button */}
                                <button
                                    onClick={() => setReplyTo(msg)}
                                    className={`absolute top-0 ${isMe ? '-left-10' : '-right-10'} p-2 text-slate-500 hover:text-blue-400 opacity-0 group-hover/msg:opacity-100 transition-all`}
                                >
                                    <Reply size={18} />
                                </button>

                                {!isMe && activeChat?.chat_type === 'group' && (
                                    <span className="block text-[10px] font-bold uppercase tracking-widest text-blue-400 mb-1">{msg.sender_name}</span>
                                )}

                                {msg.replied_to_content && (
                                    <div className="mb-2 p-2 bg-black/20 rounded-xl border-l-2 border-blue-500/50 text-[13px] opacity-80 line-clamp-2 italic">
                                        {msg.replied_to_content}
                                    </div>
                                )}

                                <p className="text-[15px] leading-relaxed mb-1">{msg.content}</p>
                                <span className={`text-[10px] block text-right font-medium ${isMe ? 'text-white/60' : 'text-slate-500'}`}>
                                    {new Date(msg.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                                </span>
                            </div>
                        </div>
                    );
                })}
                <div ref={messagesEndRef} />
            </main>

            {/* Input Area */}
            {!presence?.is_online && activeChat?.chat_type === 'personal' && (
                <div className="px-6 py-3 bg-white/5 backdrop-blur-md border-t border-white/5 flex items-center gap-3 animate-in fade-in duration-500">
                    <AlertCircle size={16} className="text-amber-500" />
                    <p className="text-xs text-slate-400 font-medium italic">
                        Agent is currently offline. Your transmission will be cached and prioritized upon wakeup.
                    </p>
                </div>
            )}

            <footer className="p-6 pt-2 relative z-20">
                {replyTo && (
                    <div className="max-w-4xl mx-auto mb-2 px-6 py-3 bg-[#18222d] border border-white/5 rounded-2xl flex items-center justify-between animate-in slide-in-from-bottom-2 duration-300">
                        <div className="flex items-center gap-3 overflow-hidden">
                            <Reply size={16} className="text-blue-500 shrink-0" />
                            <div className="overflow-hidden">
                                <p className="text-[10px] font-bold uppercase tracking-widest text-blue-400">Replying to {replyTo.sender_type === 'user' ? 'You' : replyTo.sender_name}</p>
                                <p className="text-sm text-slate-400 truncate italic">{replyTo.content}</p>
                            </div>
                        </div>
                        <button onClick={() => setReplyTo(null)} className="p-1 hover:bg-white/5 rounded-lg transition-colors text-slate-500"><X size={18} /></button>
                    </div>
                )}
                <form onSubmit={handleSend} className="max-w-4xl mx-auto flex items-end gap-3 rounded-[32px] bg-[#18222d] border border-white/5 p-2 pr-3 shadow-2xl focus-within:border-blue-500/50 transition-all duration-300">
                    <div className="flex-1 min-h-[48px] max-h-40 overflow-y-auto px-4 py-3">
                        <textarea
                            value={inputValue}
                            onChange={(e) => setInputValue(e.target.value)}
                            onKeyDown={(e) => {
                                if (e.key === 'Enter' && !e.shiftKey) {
                                    e.preventDefault();
                                    handleSend(e);
                                }
                            }}
                            placeholder="Compose encrypted message..."
                            className="w-full bg-transparent text-white placeholder-slate-500 text-[15px] outline-none resize-none align-middle"
                            rows={1}
                        />
                    </div>
                    <button
                        type="submit"
                        disabled={!inputValue.trim() || sending}
                        className={`w-11 h-11 rounded-2xl flex items-center justify-center transition-all ${inputValue.trim() && !sending ? 'bg-blue-600 text-white shadow-lg shadow-blue-600/40 hover:scale-105 active:scale-95' : 'bg-slate-700/30 text-slate-500'
                            }`}
                    >
                        {sending ? <Loader2 className="animate-spin" size={20} /> : <Send size={20} />}
                    </button>
                </form>
            </footer>
        </div>
    );
};
