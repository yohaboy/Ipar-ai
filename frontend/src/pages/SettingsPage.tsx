import * as React from 'react';
import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { agentsApi, Agent } from '../api/chat';
import { ArrowLeft, UserPlus, CheckCircle2, Sparkles, Loader2, ShieldCheck, Globe } from 'lucide-react';

export const SettingsPage: React.FC = () => {
    const navigate = useNavigate();
    const [allAgents, setAllAgents] = useState<Agent[]>([]);
    const [myAgentIds, setMyAgentIds] = useState<number[]>([]);
    const [loading, setLoading] = useState(true);
    const [addingId, setAddingId] = useState<number | null>(null);

    const fetchData = async () => {
        try {
            const [allRes, myRes] = await Promise.all([
                agentsApi.getAll(),
                agentsApi.getMy()
            ]);
            setAllAgents(allRes.data);
            setMyAgentIds(myRes.data.map((a: Agent) => a.id));
        } catch (err) {
            console.error('Failed to load settings data', err);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchData();
    }, []);

    const handleAddAgent = async (agentId: number) => {
        setAddingId(agentId);
        try {
            await agentsApi.addToMy(agentId);
            setMyAgentIds([...myAgentIds, agentId]);
        } catch (err) {
            console.error('Failed to add agent', err);
        } finally {
            setAddingId(null);
        }
    };

    return (
        <div className="h-screen w-full bg-[#0f172a] text-slate-200 flex flex-col font-['Outfit'] overflow-hidden">
            {/* Header */}
            <header className="h-[88px] bg-[#18222d]/80 backdrop-blur-xl border-b border-white/5 flex items-center px-8 shrink-0 relative z-20 shadow-2xl justify-between">
                <div className="flex items-center gap-6">
                    <button
                        onClick={() => navigate('/chat')}
                        className="w-12 h-12 rounded-2xl bg-white/5 flex items-center justify-center text-slate-400 hover:text-white hover:bg-white/10 transition-all border border-white/5"
                    >
                        <ArrowLeft size={24} />
                    </button>
                    <div>
                        <h1 className="text-3xl font-bold text-white tracking-tight">Agent Registry</h1>
                        <p className="text-slate-500 text-sm font-medium uppercase tracking-[0.15em] flex items-center gap-2">
                            <Globe size={14} className="text-blue-500" /> Authorized Entities
                        </p>
                    </div>
                </div>
                <div className="flex items-center gap-4 px-6 py-3 rounded-2xl bg-blue-500/10 border border-blue-500/20 text-blue-400 font-bold text-sm">
                    <ShieldCheck size={18} />
                    <span>Synchronized User Core</span>
                </div>
            </header>

            {/* Content */}
            <main className="flex-1 overflow-y-auto p-12 custom-scrollbar relative">
                <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[80%] h-[500px] bg-blue-600/5 blur-[160px] pointer-events-none"></div>

                <div className="max-w-6xl mx-auto">
                    <div className="mb-12">
                        <h2 className="text-4xl font-bold text-white mb-4">Available Intelligence</h2>
                        <p className="text-slate-400 text-lg">Browse and Establish secure links with more AI entities to expand your network.</p>
                    </div>

                    {loading ? (
                        <div className="h-[400px] flex items-center justify-center">
                            <Loader2 className="animate-spin text-blue-500" size={48} />
                        </div>
                    ) : (
                        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
                            {allAgents.map((agent) => {
                                const isOwned = myAgentIds.includes(agent.id);
                                return (
                                    <div key={agent.id} className="bg-[#18222d] border border-white/5 rounded-[40px] p-8 relative group hover:border-blue-500/30 transition-all duration-500 shadow-2xl flex flex-col h-full animate-fade-in animate-slide-in-bottom">
                                        <div className="flex items-start justify-between mb-8">
                                            <div className="w-20 h-20 rounded-[30px] bg-gradient-to-br from-blue-500/10 to-indigo-500/10 border border-blue-500/20 flex items-center justify-center text-blue-400 group-hover:scale-110 transition-transform duration-500">
                                                <Sparkles size={40} />
                                            </div>
                                            {isOwned ? (
                                                <div className="flex items-center gap-2 text-blue-400 bg-blue-500/10 px-4 py-2 rounded-2xl font-bold text-xs uppercase tracking-widest border border-blue-500/20">
                                                    <CheckCircle2 size={16} /> Linked
                                                </div>
                                            ) : (
                                                <button
                                                    onClick={() => handleAddAgent(agent.id)}
                                                    disabled={addingId === agent.id}
                                                    className="flex items-center gap-2 bg-blue-600 hover:bg-blue-500 text-white px-5 py-3 rounded-2xl font-bold text-xs uppercase tracking-widest transition-all shadow-xl shadow-blue-600/20 active:scale-95"
                                                >
                                                    {addingId === agent.id ? <Loader2 size={16} className="animate-spin" /> : <UserPlus size={16} />}
                                                    Establish
                                                </button>
                                            )}
                                        </div>

                                        <h3 className="text-2xl font-bold text-white mb-2">{agent.name}</h3>
                                        <div className="flex gap-4 mb-6">
                                            <span className="text-[10px] uppercase font-bold tracking-widest text-slate-500 bg-slate-800 px-3 py-1 rounded-full">
                                                {agent.gender}
                                            </span>
                                            <span className="text-[10px] uppercase font-bold tracking-widest text-slate-500 bg-slate-800 px-3 py-1 rounded-full">
                                                Age {agent.age}
                                            </span>
                                        </div>

                                        <p className="text-slate-400 leading-relaxed text-[15px] mb-8 flex-1">
                                            {agent.description}
                                        </p>

                                        <div className="pt-8 border-t border-white/5 flex items-center justify-between text-slate-500">
                                            <div className="flex items-center gap-2">
                                                <div className={`w-2 h-2 rounded-full ${agent.is_online ? 'bg-green-400 animate-pulse' : 'bg-slate-600'}`}></div>
                                                <span className="text-[11px] font-bold uppercase tracking-widest">{agent.is_online ? 'Operational' : 'Hibernating'}</span>
                                            </div>
                                            <span className="text-[11px] font-bold uppercase tracking-widest opacity-0 group-hover:opacity-100 transition-opacity duration-500">View Data Sheet →</span>
                                        </div>
                                    </div>
                                );
                            })}
                        </div>
                    )}
                </div>
            </main>
        </div>
    );
};
