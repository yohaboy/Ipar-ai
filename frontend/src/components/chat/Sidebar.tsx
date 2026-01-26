import * as React from 'react';
import { useState, useEffect } from 'react';
import { useChatStore } from '../../store/chatStore';
import { chatsApi, agentsApi } from '../../api/chat';
import { Search, MessageSquare, Users, Settings, LogOut, Loader2, Sparkles } from 'lucide-react';
import { useAuthStore } from '../../store/authStore';
import { useNavigate } from 'react-router-dom';

export const Sidebar: React.FC = () => {
    const {
        chats, setChats,
        activeChatId, setActiveChatId,
        myAgents, setMyAgents,
        activeAgentPresence, updateAgentPresence
    } = useChatStore();
    const { logout } = useAuthStore();
    const navigate = useNavigate();

    const [activeTab, setActiveTab] = useState<'personal' | 'group'>('personal');
    const [loading, setLoading] = useState(true);

    const fetchData = async () => {
        try {
            const [chatsRes, agentsRes] = await Promise.all([
                chatsApi.list(),
                agentsApi.getMy()
            ]);
            setChats(chatsRes.data);
            setMyAgents(agentsRes.data);

            // Initial presence fetch for personal chats
            agentsRes.data.forEach(async (agent) => {
                const presence = await agentsApi.getPresence(agent.id);
                updateAgentPresence(agent.id, presence.data);
            });
        } catch (err) {
            console.error('Failed to load sidebar data', err);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchData();
        // Setup polling for presence every 30 seconds
        const interval = setInterval(fetchData, 30000);
        return () => clearInterval(interval);
    }, []);

    const filteredChats = chats.filter(c => c.chat_type === activeTab);

    // Helpers to find agent info for personal chats
    const getPersonalAgent = (chatId: number) => {
        // In this system, personal chats have agents in them
        // For now, assume myAgents[index] corresponds or fetch participants
        // Simple heuristic for POC: matches order or title
        return myAgents.find(a => chats.find(c => c.id === chatId)?.title.includes(a.name));
    };

    return (
        <div className="w-80 h-full bg-[#18222d] border-r border-white/5 flex flex-col font-['Outfit'] relative z-20">
            {/* User Header */}
            <div className="p-6 pb-2">
                <div className="flex items-center justify-between mb-8">
                    <h2 className="text-2xl font-bold text-white tracking-tight flex items-center gap-3">
                        <Sparkles className="text-blue-400" size={24} />
                        Intelligence
                    </h2>
                    <button onClick={() => navigate('/settings')} className="p-2 hover:bg-white/5 rounded-xl transition-colors text-slate-400">
                        <Settings size={20} />
                    </button>
                </div>

                {/* Search */}
                <div className="relative group mb-6">
                    <Search className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500 group-focus-within:text-blue-400 transition-colors" size={18} />
                    <input
                        type="text"
                        placeholder="Search transmissions..."
                        className="w-full pl-12 pr-4 py-2.5 bg-[#242f3d] border border-transparent focus:border-blue-500/50 rounded-2xl text-sm text-white placeholder-slate-500 transition-all outline-none"
                    />
                </div>

                {/* Tabs */}
                <div className="flex bg-[#242f3d] p-1 rounded-2xl mb-4 border border-white/5">
                    <button
                        onClick={() => setActiveTab('personal')}
                        className={`flex-1 flex items-center justify-center gap-2 py-2 text-xs font-bold uppercase tracking-widest rounded-xl transition-all ${activeTab === 'personal' ? 'bg-blue-600 text-white shadow-lg shadow-blue-600/20' : 'text-slate-400 hover:text-slate-200'
                            }`}
                    >
                        <MessageSquare size={14} /> Personal
                    </button>
                    <button
                        onClick={() => setActiveTab('group')}
                        className={`flex-1 flex items-center justify-center gap-2 py-2 text-xs font-bold uppercase tracking-widest rounded-xl transition-all ${activeTab === 'group' ? 'bg-blue-600 text-white shadow-lg shadow-blue-600/20' : 'text-slate-400 hover:text-slate-200'
                            }`}
                    >
                        <Users size={14} /> Groups
                    </button>
                </div>
            </div>

            {/* Chat List */}
            <div className="flex-1 overflow-y-auto px-3 py-2 custom-scrollbar">
                {loading ? (
                    <div className="h-full flex items-center justify-center">
                        <Loader2 className="text-blue-500 animate-spin" size={32} />
                    </div>
                ) : filteredChats.length === 0 ? (
                    <div className="h-full flex flex-col items-center justify-center text-center p-8">
                        <div className="w-12 h-12 bg-white/5 rounded-full flex items-center justify-center mb-4">
                            {activeTab === 'personal' ? <MessageSquare className="text-slate-600" /> : <Users className="text-slate-600" />}
                        </div>
                        <p className="text-sm text-slate-500 font-medium">No active transmissions</p>
                        <button className="mt-4 text-xs text-blue-400 font-bold uppercase tracking-widest hover:text-blue-300 transition-colors">
                            Initialize Link +
                        </button>
                    </div>
                ) : (
                    filteredChats.map((chat) => {
                        const agent = getPersonalAgent(chat.id);
                        const presence = agent ? activeAgentPresence[agent.id] : null;

                        return (
                            <div
                                key={chat.id}
                                onClick={() => setActiveChatId(chat.id)}
                                className={`p-4 mb-1 rounded-[24px] cursor-pointer group transition-all duration-300 transform active:scale-[0.98] ${activeChatId === chat.id
                                    ? 'bg-blue-600 shadow-xl shadow-blue-600/20'
                                    : 'hover:bg-white/5'
                                    }`}
                            >
                                <div className="flex gap-4 items-center">
                                    {/* Avatar with Presence Ring */}
                                    <div className="relative">
                                        <div className={`w-12 h-12 rounded-[18px] bg-gradient-to-br flex items-center justify-center text-white font-bold text-lg ${activeChatId === chat.id ? 'from-white/20 to-white/10' : 'from-blue-600 to-indigo-600'
                                            }`}>
                                            {chat.title[0]}
                                        </div>
                                        {activeTab === 'personal' && agent && (
                                            <div className={`absolute -bottom-1 -right-1 w-4 h-4 rounded-full border-[3px] border-[#18222d] ${presence?.is_online ? 'bg-green-400 animate-pulse' : 'bg-slate-500'
                                                }`}></div>
                                        )}
                                    </div>

                                    {/* Info */}
                                    <div className="flex-1 min-w-0">
                                        <div className="flex justify-between items-start mb-0.5">
                                            <h3 className={`font-bold truncate text-sm tracking-tight ${activeChatId === chat.id ? 'text-white' : 'text-slate-200'
                                                }`}>
                                                {chat.title}
                                            </h3>
                                            <span className={`text-[10px] font-medium ${activeChatId === chat.id ? 'text-white/60' : 'text-slate-500'
                                                }`}>
                                                {new Date(chat.last_message_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                                            </span>
                                        </div>
                                        <p className={`text-xs truncate ${activeChatId === chat.id ? 'text-white/80' : 'text-slate-400'
                                            }`}>
                                            {activeTab === 'personal' && presence ? (
                                                <span className={presence.is_online ? 'text-blue-300 font-medium' : ''}>
                                                    {presence.status_text}
                                                </span>
                                            ) : (
                                                'Secure transmission active...'
                                            )}
                                        </p>
                                    </div>
                                </div>
                            </div>
                        );
                    })
                )}
            </div>

            {/* Create Actions */}
            <div className="p-4 border-t border-white/5 flex gap-2">
                <button
                    onClick={() => logout()}
                    className="flex-1 py-3 px-4 rounded-2xl bg-red-500/10 hover:bg-red-500/20 text-red-500 text-xs font-bold uppercase tracking-widest transition-all flex items-center justify-center gap-2"
                >
                    <LogOut size={16} /> Disconnect
                </button>
            </div>
        </div>
    );
};
