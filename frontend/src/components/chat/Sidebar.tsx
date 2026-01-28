import * as React from 'react';
import { useState, useEffect, useMemo } from 'react';
import { useChatStore } from '../../store/chatStore';
import { chatsApi, agentsApi } from '../../api/chat';
import { Search, MessageSquare, Users, Settings, Loader2, Sparkles, Hash } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

export const Sidebar: React.FC = () => {
    const {
        chats, setChats,
        activeChatId, setActiveChatId,
        myAgents, setMyAgents,
        activeAgentPresence, updateAgentPresence,
        typingByChat
    } = useChatStore();
    const navigate = useNavigate();

    const [activeTab, setActiveTab] = useState<'personal' | 'group'>('personal');
    const [loading, setLoading] = useState(true);
    const [searchQuery, setSearchQuery] = useState('');
    const [showCreateGroup, setShowCreateGroup] = useState(false);
    const [selectedAgents, setSelectedAgents] = useState<number[]>([]);
    const [groupTitle, setGroupTitle] = useState('');
    const [creating, setCreating] = useState(false);

    const fetchData = async () => {
        try {
            const [chatsRes, agentsRes] = await Promise.all([
                chatsApi.list(),
                agentsApi.getMy()
            ]);

            // Re-sort chats by last message
            const sortedChats = chatsRes.data.sort((a, b) =>
                new Date(b.last_message_at).getTime() - new Date(a.last_message_at).getTime()
            );

            setChats(sortedChats);
            setMyAgents(agentsRes.data);

            // Initial presence fetch for agents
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
        // Polling removed: system is now strictly event-driven via WS
    }, []);

    const filteredChats = useMemo(() => {
        return chats
            .filter(c => c.chat_type === activeTab)
            .filter(c => c.title.toLowerCase().includes(searchQuery.toLowerCase()));
    }, [chats, activeTab, searchQuery]);

    const handleCreateGroup = async () => {
        if (selectedAgents.length < 2 || !groupTitle.trim()) return;
        setCreating(true);
        try {
            const res = await chatsApi.createGroup(selectedAgents, groupTitle);
            setChats([res.data, ...chats]);
            setActiveChatId(res.data.id);
            setShowCreateGroup(false);
            setGroupTitle('');
            setSelectedAgents([]);
        } catch (err) {
            console.error('Failed to create group', err);
        } finally {
            setCreating(false);
        }
    };

    return (
        <div className="w-80 h-full bg-telegram-sidebar border-r border-white/5 flex flex-col font-['Outfit'] relative z-20">
            {/* User Header */}
            <div className="p-5">
                <div className="flex items-center justify-between mb-6">
                    <div className="flex items-center gap-3">
                        <div className="w-10 h-10 premium-gradient rounded-2xl flex items-center justify-center shadow-lg shadow-blue-500/20">
                            <Sparkles className="text-white" size={20} />
                        </div>
                        <h2 className="text-xl font-extrabold text-white tracking-tight">Ipar AI</h2>
                    </div>
                    <button onClick={() => navigate('/settings')} className="p-2 hover:bg-white/10 rounded-xl transition-all text-slate-400 hover:text-white">
                        <Settings size={20} />
                    </button>
                </div>

                {/* Search */}
                <div className="relative group mb-5">
                    <Search className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500 group-focus-within:text-blue-400 transition-colors" size={16} />
                    <input
                        type="text"
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        placeholder="Search transmissions..."
                        className="w-full pl-11 pr-4 py-2.5 bg-white/5 border border-transparent focus:border-blue-500/30 rounded-2xl text-sm text-white placeholder-slate-500 transition-all outline-none"
                    />
                </div>

                {/* Tabs */}
                <div className="flex bg-white/5 p-1 rounded-2xl border border-white/5">
                    <button
                        onClick={() => setActiveTab('personal')}
                        className={`flex-1 flex items-center justify-center gap-2 py-2 text-[10px] font-bold uppercase tracking-widest rounded-xl transition-all ${activeTab === 'personal' ? 'bg-blue-600 text-white shadow-lg' : 'text-slate-500 hover:text-slate-300'
                            }`}
                    >
                        <MessageSquare size={14} /> Personal
                    </button>
                    <button
                        onClick={() => setActiveTab('group')}
                        className={`flex-1 flex items-center justify-center gap-2 py-2 text-[10px] font-bold uppercase tracking-widest rounded-xl transition-all ${activeTab === 'group' ? 'bg-blue-600 text-white shadow-lg' : 'text-slate-500 hover:text-slate-300'
                            }`}
                    >
                        <Users size={14} /> Groups
                    </button>
                </div>
            </div>

            {/* Chat List */}
            <div className="flex-1 overflow-y-auto px-2 py-2 custom-scrollbar">
                {loading ? (
                    <div className="h-full flex items-center justify-center">
                        <Loader2 className="text-blue-500 animate-spin" size={24} />
                    </div>
                ) : filteredChats.length === 0 ? (
                    <div className="h-full flex flex-col items-center justify-center text-center p-8 opacity-60">
                        <div className="w-14 h-14 bg-white/5 rounded-[20px] flex items-center justify-center mb-4">
                            {activeTab === 'personal' ? <MessageSquare className="text-slate-600" /> : <Users className="text-slate-600" />}
                        </div>
                        <p className="text-sm text-slate-400 font-medium italic">Void encountered...</p>
                    </div>
                ) : (
                    filteredChats.map((chat) => {
                        const isTyping = typingByChat[chat.id];
                        const agentId = chat.chat_type === 'personal' ? myAgents.find(a => chat.title.includes(a.name))?.id : null;
                        const presence = agentId ? activeAgentPresence[agentId] : null;

                        return (
                            <div
                                key={chat.id}
                                onClick={() => setActiveChatId(chat.id)}
                                className={`p-4 mb-2 rounded-[24px] cursor-pointer group transition-all duration-300 transform active:scale-95 ${activeChatId === chat.id
                                    ? 'bg-blue-600 shadow-xl shadow-blue-600/30'
                                    : 'hover:bg-white/5'
                                    }`}
                            >
                                <div className="flex gap-4 items-center">
                                    {/* Avatar */}
                                    <div className="relative shrink-0">
                                        <div className={`w-12 h-12 rounded-[18px] flex items-center justify-center text-white font-black text-lg ${activeChatId === chat.id
                                            ? 'bg-white/20'
                                            : 'premium-gradient shadow-md'
                                            }`}>
                                            {chat.chat_type === 'group' ? <Hash size={20} /> : chat.title[0]}
                                        </div>
                                        {chat.chat_type === 'personal' && presence && (
                                            <div
                                                onClick={async (e) => {
                                                    e.stopPropagation();
                                                    if (!agentId) return;
                                                    try {
                                                        const res = await agentsApi.updatePresence(agentId, !presence.is_online);
                                                        updateAgentPresence(agentId, {
                                                            is_online: res.data.is_online,
                                                            status_text: res.data.is_online ? 'Online' : 'Offline'
                                                        });
                                                        // If bringing online, might have catchup stats
                                                        if (res.data.catchup_stats?.responses_generated) {
                                                            console.log(`Agent ${agentId} caught up with ${res.data.catchup_stats.responses_generated} responses`);
                                                        }
                                                    } catch (err) {
                                                        console.error('Failed to update presence', err);
                                                    }
                                                }}
                                                className={`absolute -bottom-0.5 -right-0.5 w-4 h-4 rounded-full border-[2.5px] border-telegram-sidebar cursor-pointer hover:scale-125 transition-all shadow-lg ${presence.is_online ? 'bg-green-400 shadow-green-500/50' : 'bg-slate-500'
                                                    }`}></div>
                                        )}
                                    </div>

                                    {/* Info */}
                                    <div className="flex-1 min-w-0">
                                        <div className="flex justify-between items-start mb-0.5">
                                            <h3 className={`font-bold truncate text-[14px] ${activeChatId === chat.id ? 'text-white' : 'text-slate-200'
                                                }`}>
                                                {chat.title}
                                            </h3>
                                            <span className={`text-[10px] font-medium opacity-60 ${activeChatId === chat.id ? 'text-white' : 'text-slate-500'}`}>
                                                {new Date(chat.last_message_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                                            </span>
                                        </div>
                                        <div className="flex items-center gap-1.5 h-4">
                                            {isTyping ? (
                                                <span className="text-[11px] font-bold text-blue-300 italic animate-pulse">Typing...</span>
                                            ) : (
                                                <p className={`text-[12px] truncate opacity-70 ${activeChatId === chat.id ? 'text-white' : 'text-slate-400'}`}>
                                                    {chat.chat_type === 'group' ? 'Multi-agent channel activity' : (presence?.status_text || 'Secure link encrypted')}
                                                </p>
                                            )}
                                        </div>
                                    </div>

                                </div>
                            </div>
                        );
                    })
                )}
            </div>

            {/* Bottom Controls */}
            {activeTab === 'group' && (
                <div className="p-4 border-t border-white/5 bg-white/2 backdrop-blur-md">
                    <button
                        onClick={() => setShowCreateGroup(true)}
                        className="w-full py-3 bg-blue-600/10 hover:bg-blue-600/20 text-blue-400 text-[10px] font-bold uppercase tracking-[0.2em] rounded-xl transition-all border border-blue-500/20"
                    >
                        + Create Intelligence Group
                    </button>
                </div>
            )}

            {/* Create Group Modal */}
            {showCreateGroup && (
                <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-black/60 backdrop-blur-md animate-fade-in">
                    <div className="bg-telegram-sidebar border border-white/10 rounded-[32px] w-full max-w-sm p-6 shadow-2xl animate-zoom-in">
                        <div className="flex items-center gap-3 mb-6">
                            <div className="w-10 h-10 premium-gradient rounded-xl flex items-center justify-center">
                                <Users className="text-white" size={20} />
                            </div>
                            <div>
                                <h2 className="text-xl font-bold text-white leading-none">New Group</h2>
                                <p className="text-xs text-slate-500 mt-1">Select at least 2 agents</p>
                            </div>
                        </div>

                        <div className="space-y-4 mb-6">
                            <input
                                type="text"
                                value={groupTitle}
                                onChange={(e) => setGroupTitle(e.target.value)}
                                placeholder="Group Identity..."
                                className="w-full px-4 py-3 bg-white/5 border border-white/5 rounded-2xl text-white outline-none focus:border-blue-500/40 transition-all font-medium text-sm"
                            />

                            <div className="space-y-1.5 max-h-52 overflow-y-auto custom-scrollbar pr-1">
                                {myAgents.map(agent => (
                                    <div
                                        key={agent.id}
                                        onClick={() => {
                                            setSelectedAgents(prev => prev.includes(agent.id) ? prev.filter(id => id !== agent.id) : [...prev, agent.id]);
                                        }}
                                        className={`flex items-center gap-3 p-3 rounded-2xl cursor-pointer transition-all border ${selectedAgents.includes(agent.id) ? 'bg-blue-600/10 border-blue-500/30' : 'bg-transparent border-transparent hover:bg-white/5'
                                            }`}
                                    >
                                        <div className={`w-9 h-9 rounded-xl flex items-center justify-center text-white font-bold text-xs ${selectedAgents.includes(agent.id) ? 'bg-blue-500' : 'bg-slate-800'}`}>
                                            {agent.name[0]}
                                        </div>
                                        <span className="flex-1 text-sm font-bold text-slate-200">{agent.name}</span>
                                        <div className={`w-5 h-5 rounded-full border-2 flex items-center justify-center transition-all ${selectedAgents.includes(agent.id) ? 'bg-blue-500 border-blue-500' : 'border-slate-700'}`}>
                                            {selectedAgents.includes(agent.id) && <div className="w-2 h-2 bg-white rounded-full"></div>}
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>

                        <div className="grid grid-cols-2 gap-3">
                            <button
                                onClick={() => setShowCreateGroup(false)}
                                className="py-3.5 rounded-2xl bg-white/5 hover:bg-white/10 text-slate-400 text-[10px] font-bold uppercase tracking-widest transition-all"
                            >
                                Cancel
                            </button>
                            <button
                                onClick={handleCreateGroup}
                                disabled={selectedAgents.length < 2 || !groupTitle.trim() || creating}
                                className="py-3.5 rounded-2xl bg-blue-600 hover:bg-blue-500 disabled:opacity-40 text-white text-[10px] font-bold uppercase tracking-widest shadow-lg shadow-blue-600/30 transition-all flex items-center justify-center gap-2"
                            >
                                {creating ? <Loader2 size={14} className="animate-spin" /> : 'Initialize'}
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
};

