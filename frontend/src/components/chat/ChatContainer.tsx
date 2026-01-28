import * as React from 'react';
import { useEffect, useRef, useState, useCallback } from 'react';
import { useChatStore } from '../../store/chatStore';
import { chatsApi } from '../../api/chat';
import { wsService } from '../../services/websocket';
import { Send, MoreVertical, Phone, Info, Loader2, Sparkles, AlertCircle, Reply, X, ArrowDown } from 'lucide-react';

export const ChatContainer: React.FC = () => {
    const {
        activeChatId, messages, syncMessages,
        addMessage, chats, activeAgentPresence,
        myAgents, typingEntities, activeChatParticipants,
        setActiveChatParticipants
    } = useChatStore();

    const [inputValue, setInputValue] = useState('');
    const [sending, setSending] = useState(false);
    const [replyTo, setReplyTo] = useState<any>(null);
    const [showScrollBottom, setShowScrollBottom] = useState(false);
    const [isInitialLoad, setIsInitialLoad] = useState(true);

    const messagesEndRef = useRef<HTMLDivElement>(null);
    const mainRef = useRef<HTMLDivElement>(null);
    const typingTimeoutRef = useRef<any>(null);

    const activeChat = chats.find(c => c.id === activeChatId);

    // Accurate agent identification using participants
    const activeAgentParticipant = activeChat?.chat_type === 'personal'
        ? activeChatParticipants[0]
        : null;

    const activeAgent = activeAgentParticipant
        ? myAgents.find(a => a.id === activeAgentParticipant.agent_id)
        : null;

    const presence = activeAgent ? activeAgentPresence[activeAgent.id] : null;

    const fetchMessages = useCallback(async () => {
        if (!activeChatId) return;
        try {
            // Fetch messages and details in parallel
            const [msgRes, detailRes] = await Promise.all([
                chatsApi.getMessages(activeChatId),
                chatsApi.getDetails(activeChatId)
            ]);

            syncMessages(msgRes.data.messages.reverse());
            setActiveChatParticipants(detailRes.data.participants);
            setIsInitialLoad(false);
        } catch (err) {
            console.error('Failed to load chat data', err);
        }
    }, [activeChatId, syncMessages, setActiveChatParticipants]);

    useEffect(() => {
        setIsInitialLoad(true);
        fetchMessages();
    }, [activeChatId, fetchMessages]);


    useEffect(() => {
        if (isInitialLoad) {
            messagesEndRef.current?.scrollIntoView({ behavior: 'auto' });
        } else {
            messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
        }
    }, [messages, isInitialLoad]);

    const handleScroll = (e: React.UIEvent<HTMLElement>) => {
        const target = e.currentTarget;
        const diff = target.scrollHeight - target.scrollTop - target.clientHeight;
        setShowScrollBottom(diff > 100);
    };

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    };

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
            setInputValue(content); // Restore input on failure
        } finally {
            setSending(false);
        }
    };

    const isLocalTypingRef = useRef(false);

    const handleTyping = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
        setInputValue(e.target.value);
        if (!activeChatId) return;

        // State transition: false -> true (Typing Started)
        if (!isLocalTypingRef.current) {
            isLocalTypingRef.current = true;
            wsService.sendTyping(activeChatId, true);
        }

        // Debounce: Clear existing timeout and set a new one
        if (typingTimeoutRef.current) clearTimeout(typingTimeoutRef.current);

        typingTimeoutRef.current = setTimeout(() => {
            // State transition: true -> false (Typing Stopped)
            if (isLocalTypingRef.current) {
                isLocalTypingRef.current = false;
                wsService.sendTyping(activeChatId, false);
            }
        }, 3000); // 3-second debounce window
    };

    if (!activeChatId) {
        return (
            <div className="h-full flex flex-col items-center justify-center bg-telegram-bg text-center p-12 relative overflow-hidden font-['Outfit']">
                <div className="absolute inset-0 bg-blue-500/5 blur-[120px] pointer-events-none"></div>
                <div className="w-24 h-24 premium-gradient rounded-[40px] flex items-center justify-center mb-8 animate-zoom-in shadow-2xl shadow-blue-500/20">
                    <Sparkles size={48} className="text-white" />
                </div>
                <h2 className="text-4xl font-black text-white mb-4 animate-slide-in-bottom">Establish Link</h2>
                <p className="text-slate-500 max-w-sm mx-auto leading-relaxed animate-fade-in delay-200 text-sm">
                    Select a neural frequency from the sidebar to begin bi-directional synchronization.
                </p>
            </div>
        );
    }

    return (
        <div className="h-full flex flex-col bg-telegram-bg relative font-['Outfit'] overflow-hidden">
            {/* Background Texture Overlay */}
            <div className="absolute inset-0 pointer-events-none chat-bg opacity-30"></div>

            {/* Header */}
            <header className="h-[76px] glass-effect !bg-[#121b26]/90 flex items-center justify-between px-6 shrink-0 relative z-30 shadow-2xl">
                <div className="flex items-center gap-4">
                    <div className="relative">
                        <div className="w-12 h-12 rounded-[18px] premium-gradient flex items-center justify-center text-white font-black text-xl shadow-lg">
                            {activeChat?.title[0]}
                        </div>
                        {activeChat?.chat_type === 'personal' && presence?.is_online && (
                            <div className="absolute -bottom-0.5 -right-0.5 w-4 h-4 rounded-full border-[3px] border-[#121b26] bg-green-400"></div>
                        )}
                    </div>
                    <div>
                        <h3 className="font-bold text-white tracking-tight text-lg">{activeChat?.title}</h3>
                        <p className={`text-[11px] font-bold uppercase tracking-[0.15em] ${presence?.is_online || activeChat?.chat_type === 'group' ? 'text-blue-400' : 'text-slate-500'}`}>
                            {activeChat?.chat_type === 'group'
                                ? (() => {
                                    const onlineCount = activeChatParticipants.filter(p => activeAgentPresence[p.agent_id]?.is_online).length;
                                    return `${activeChat.participant_count} Synchronized Entities | ${onlineCount} Online`;
                                })()
                                : (presence?.status_text || 'Transmission Secure')
                            }
                        </p>

                    </div>
                </div>
                <div className="flex items-center gap-2 text-slate-400">
                    <button className="p-2.5 hover:bg-white/10 rounded-xl transition-all hover:text-white"><Phone size={20} /></button>
                    <button className="p-2.5 hover:bg-white/10 rounded-xl transition-all hover:text-white"><Info size={20} /></button>
                    <button className="p-2.5 hover:bg-white/10 rounded-xl transition-all hover:text-white"><MoreVertical size={20} /></button>
                </div>
            </header>

            {/* Messages Area */}
            <main
                ref={mainRef}
                onScroll={handleScroll}
                className="flex-1 overflow-y-auto px-6 py-10 relative z-20 custom-scrollbar flex flex-col gap-5"
            >
                {messages.length === 0 && !isInitialLoad && (
                    <div className="flex flex-col items-center justify-center h-full text-center animate-fade-in">
                        <div className="bg-white/5 backdrop-blur-xl border border-white/5 rounded-[32px] p-10 max-w-sm shadow-2xl">
                            <Sparkles className="text-blue-500 mx-auto mb-6 opacity-50" size={40} />
                            <p className="text-slate-300 font-bold mb-2">Protocol Initialized</p>
                            <p className="text-slate-500 text-xs leading-relaxed">Encrypted channel established. Be the first to transmit into the void.</p>
                        </div>
                    </div>
                )}

                {messages.map((msg, idx) => {
                    const isMe = msg.sender_type === 'user';
                    const showName = !isMe && activeChat?.chat_type === 'group';
                    const prevMsg = messages[idx - 1];
                    const isSpaced = prevMsg && prevMsg.sender_name !== msg.sender_name;

                    return (
                        <div key={msg.id} className={`flex ${isMe ? 'justify-end' : 'justify-start'} animate-fade-in ${isSpaced ? 'mt-4' : 'mt-1'} group/msg relative`}>
                            <div className={`max-w-[70%] px-5 py-3.5 relative transition-all duration-300 ${isMe
                                ? 'message-me text-white rounded-[24px] rounded-tr-none'
                                : 'message-other text-slate-100 rounded-[24px] rounded-tl-none'
                                }`}>

                                {/* Reply Action Button */}
                                <button
                                    onClick={() => setReplyTo(msg)}
                                    className={`absolute top-1/2 -translate-y-1/2 ${isMe ? '-left-12' : '-right-12'} p-2.5 text-slate-600 hover:text-blue-400 opacity-0 group-hover/msg:opacity-100 transition-all active:scale-90`}
                                >
                                    <Reply size={20} />
                                </button>

                                {showName && (
                                    <span className="block text-[10px] font-black uppercase tracking-widest text-blue-300 mb-1.5 opacity-80">{msg.sender_name}</span>
                                )}

                                {msg.replied_to_content && (
                                    <div className="mb-2.5 p-2.5 bg-black/15 rounded-xl border-l-3 border-blue-400/40 text-[12px] opacity-70 line-clamp-2 italic font-medium">
                                        {msg.replied_to_content}
                                    </div>
                                )}

                                <p className="text-[14px] leading-relaxed font-medium whitespace-pre-wrap">{msg.content}</p>

                                <div className="flex items-center justify-end gap-1.5 mt-1 opacity-50">
                                    <span className="text-[9px] font-bold">
                                        {new Date(msg.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                                    </span>
                                </div>
                            </div>
                        </div>
                    );
                })}
                <div ref={messagesEndRef} className="h-4" />
            </main>

            {/* Floating Indicators */}
            {typingEntities.size > 0 && (
                <div className="absolute bottom-32 left-8 z-30 flex items-center gap-2 bg-[#121b26]/80 backdrop-blur-md px-4 py-2 rounded-2xl border border-white/5 animate-slide-in-bottom">
                    <div className="flex gap-1">
                        <span className="w-1.5 h-1.5 bg-blue-500 rounded-full animate-bounce"></span>
                        <span className="w-1.5 h-1.5 bg-blue-500 rounded-full animate-bounce delay-100"></span>
                        <span className="w-1.5 h-1.5 bg-blue-500 rounded-full animate-bounce delay-200"></span>
                    </div>
                    <span className="text-[10px] font-bold text-slate-400 uppercase tracking-widest">
                        {Array.from(typingEntities).map(id => {
                            const agent = myAgents.find(a => a.id === id);
                            return agent ? agent.name : 'Unknown';
                        }).join(', ')} processing...
                    </span>
                </div>
            )}


            {showScrollBottom && (
                <button
                    onClick={scrollToBottom}
                    className="absolute bottom-32 right-8 z-30 w-12 h-12 rounded-2xl bg-[#121b26]/90 backdrop-blur-md flex items-center justify-center text-blue-400 border border-white/10 shadow-2xl hover:bg-blue-600 hover:text-white transition-all transform hover:-translate-y-1 active:scale-90"
                >
                    <ArrowDown size={20} />
                </button>
            )}

            {/* Dynamic Status Bar */}
            {!presence?.is_online && activeChat?.chat_type === 'personal' && (
                <div className="mx-6 mb-2 px-5 py-2.5 bg-amber-500/5 backdrop-blur-md border border-amber-500/10 rounded-2xl flex items-center gap-3 animate-fade-in">
                    <AlertCircle size={14} className="text-amber-500" />
                    <p className="text-[10px] text-amber-500/80 font-bold uppercase tracking-widest">
                        Neural link disconnected. Messages will be stored in persistent cache.
                    </p>
                </div>
            )}

            {/* Input Footer */}
            <footer className="p-6 pt-0 relative z-30">
                <div className="max-w-4xl mx-auto space-y-3">
                    {replyTo && (
                        <div className="px-5 py-3 glass-effect rounded-[22px] flex items-center justify-between animate-slide-in-bottom shadow-lg">
                            <div className="flex items-center gap-4 overflow-hidden">
                                <Reply size={18} className="text-blue-400 shrink-0" />
                                <div className="overflow-hidden">
                                    <p className="text-[9px] font-black uppercase tracking-[0.2em] text-blue-400">Contextual Reference</p>
                                    <p className="text-sm text-slate-400 truncate italic font-medium">{replyTo.content}</p>
                                </div>
                            </div>
                            <button onClick={() => setReplyTo(null)} className="p-1.5 hover:bg-white/10 rounded-lg transition-all text-slate-500"><X size={18} /></button>
                        </div>
                    )}

                    <form onSubmit={handleSend} className="flex items-end gap-3 glass-effect !bg-[#121b26]/60 p-2.5 pr-4 rounded-[32px] shadow-2xl border border-white/10 focus-within:border-blue-500/30 transition-all duration-500">
                        <div className="flex-1 min-h-[48px] max-h-48 overflow-y-auto px-5 py-3">
                            <textarea
                                value={inputValue}
                                onChange={handleTyping}
                                onKeyDown={(e) => {
                                    if (e.key === 'Enter' && !e.shiftKey) {
                                        e.preventDefault();
                                        handleSend(e);
                                    }
                                }}
                                placeholder="Transmit encrypted thought..."
                                className="w-full bg-transparent text-white placeholder-slate-600 text-[15px] font-medium outline-none resize-none align-middle"
                                rows={1}
                            />
                        </div>
                        <button
                            type="submit"
                            disabled={!inputValue.trim() || sending}
                            className={`w-11 h-11 rounded-[18px] flex items-center justify-center transition-all duration-300 ${inputValue.trim() && !sending
                                ? 'premium-gradient text-white shadow-lg shadow-blue-600/30 hover:scale-105 active:scale-95'
                                : 'bg-white/5 text-slate-600'
                                }`}
                        >
                            {sending ? <Loader2 className="animate-spin" size={20} /> : <Send size={20} />}
                        </button>
                    </form>
                </div>
            </footer>
        </div>
    );
};
