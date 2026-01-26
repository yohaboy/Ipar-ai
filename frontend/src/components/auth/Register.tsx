import * as React from 'react';
import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { authApi } from '../../api/auth';
import { agentsApi, Agent } from '../../api/chat';
import { useAuthStore } from '../../store/authStore';
import { Mail, Lock, User, Loader2, Sparkles, CheckCircle2 } from 'lucide-react';

export const Register: React.FC = () => {
    const navigate = useNavigate();
    const login = useAuthStore((state) => state.login);

    const [step, setStep] = useState(1); // 1: User Info, 2: Agent Selection
    const [starters, setStarters] = useState<Agent[]>([]);
    const [selectedAgentId, setSelectedAgentId] = useState<number | null>(null);

    const [formData, setFormData] = useState({
        email: '',
        password: '',
        age: 18,
    });

    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);

    useEffect(() => {
        if (step === 2) {
            agentsApi.getStarters().then(res => setStarters(res.data));
        }
    }, [step]);

    const handleNext = (e: React.FormEvent) => {
        e.preventDefault();
        if (formData.email && formData.password && formData.age >= 18) {
            setStep(2);
        } else {
            setError('Please fill in all details correctly.');
        }
    };

    const handleRegister = async () => {
        if (!selectedAgentId) return;
        setError('');
        setLoading(true);

        try {
            const response = await authApi.register({
                ...formData,
                selected_agent_id: selectedAgentId
            });
            login(response.data.access_token);
            navigate('/chat');
        } catch (err: any) {
            setError(err.response?.data?.detail || 'Registration failed.');
            setStep(1);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="min-h-screen w-full bg-[#0f172a] flex items-center justify-center relative overflow-hidden px-4 font-['Outfit']">
            {/* Ambient Background */}
            <div className="absolute top-0 left-0 w-full h-full bg-[radial-gradient(circle_at_50%_50%,_rgba(51,144,236,0.05),_transparent_50%)]"></div>
            <div className="absolute -top-[10%] -right-[10%] w-[50%] h-[50%] bg-blue-500/10 rounded-full blur-[120px] animate-pulse"></div>
            <div className="absolute -bottom-[10%] -left-[10%] w-[50%] h-[50%] bg-purple-500/10 rounded-full blur-[120px] animate-pulse" style={{ animationDelay: '2s' }}></div>

            <div className="max-w-4xl w-full flex flex-col items-center z-10">
                {/* Header Section */}
                <div className="text-center mb-12 animate-fade-in animate-slide-in-bottom duration-700">
                    <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-blue-500/10 border border-blue-500/20 text-blue-400 text-sm font-semibold mb-6">
                        <Sparkles size={16} />
                        <span>Experience Next-Gen Connection</span>
                    </div>
                    <h1 className="text-5xl md:text-6xl font-bold text-white tracking-tight mb-4">
                        {step === 1 ? 'Create Your Account' : 'Choose Your Companion'}
                    </h1>
                    <p className="text-slate-400 text-lg">
                        {step === 1 ? 'Join the future of intimate AI interaction.' : 'Select the personality you want to link with first.'}
                    </p>
                </div>

                {error && (
                    <div className="w-full max-w-md bg-red-500/10 border border-red-500/20 text-red-400 px-6 py-4 rounded-2xl mb-8 flex items-center gap-3 animate-shake">
                        <div className="w-1.5 h-6 bg-red-500 rounded-full"></div>
                        <span className="text-sm font-medium">{error}</span>
                    </div>
                )}

                {step === 1 ? (
                    /* Step 1: User Info */
                    <form onSubmit={handleNext} className="w-full max-w-md space-y-5 animate-slide-in-right">
                        <div className="space-y-2">
                            <label className="text-slate-400 text-sm font-semibold ml-2">Email Address</label>
                            <div className="relative group">
                                <Mail className="absolute left-5 top-1/2 -translate-y-1/2 text-slate-500 group-focus-within:text-blue-400 transition-colors" size={20} />
                                <input
                                    type="email"
                                    required
                                    placeholder="name@example.com"
                                    value={formData.email}
                                    onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                                    className="w-full pl-14 pr-6 py-4 bg-slate-800/40 backdrop-blur-xl border border-white/5 rounded-2xl text-white placeholder-slate-600 focus:outline-none focus:border-blue-500/50 transition-all shadow-xl"
                                />
                            </div>
                        </div>

                        <div className="space-y-2">
                            <label className="text-slate-400 text-sm font-semibold ml-2">Secure Password</label>
                            <div className="relative group">
                                <Lock className="absolute left-5 top-1/2 -translate-y-1/2 text-slate-500 group-focus-within:text-blue-400 transition-colors" size={20} />
                                <input
                                    type="password"
                                    required
                                    minLength={8}
                                    placeholder="••••••••"
                                    value={formData.password}
                                    onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                                    className="w-full pl-14 pr-6 py-4 bg-slate-800/40 backdrop-blur-xl border border-white/5 rounded-2xl text-white placeholder-slate-600 focus:outline-none focus:border-blue-500/50 transition-all shadow-xl"
                                />
                            </div>
                        </div>

                        <div className="space-y-2">
                            <label className="text-slate-400 text-sm font-semibold ml-2">Your Age (18+)</label>
                            <div className="relative group">
                                <User className="absolute left-5 top-1/2 -translate-y-1/2 text-slate-500 group-focus-within:text-blue-400 transition-colors" size={20} />
                                <input
                                    type="number"
                                    required
                                    min={18}
                                    value={formData.age}
                                    onChange={(e) => setFormData({ ...formData, age: parseInt(e.target.value) })}
                                    className="w-full pl-14 pr-6 py-4 bg-slate-800/40 backdrop-blur-xl border border-white/5 rounded-2xl text-white focus:outline-none focus:border-blue-500/50 transition-all shadow-xl"
                                />
                            </div>
                        </div>

                        <button
                            type="submit"
                            className="w-full bg-blue-600 hover:bg-blue-500 text-white font-bold py-5 rounded-2xl shadow-[0_0_20px_rgba(37,99,235,0.3)] transition-all active:scale-[0.98] mt-4"
                        >
                            Select Your Agent
                        </button>

                        <p className="text-center text-slate-500 text-sm mt-6">
                            Already a member? <button onClick={() => navigate('/login')} className="text-blue-400 font-semibold hover:underline">Sign In</button>
                        </p>
                    </form>
                ) : (
                    /* Step 2: Agent Selection */
                    <div className="w-full max-w-5xl animate-slide-in-left">
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-8 mb-12">
                            {starters.map((agent) => (
                                <div
                                    key={agent.id}
                                    onClick={() => setSelectedAgentId(agent.id)}
                                    className={`relative group cursor-pointer p-8 rounded-[32px] border-2 transition-all duration-500 ${selectedAgentId === agent.id
                                        ? 'bg-blue-600/10 border-blue-500 shadow-[0_0_40px_rgba(37,99,235,0.15)] scale-[1.02]'
                                        : 'bg-slate-800/20 border-white/5 hover:border-white/10 hover:bg-slate-800/30'
                                        }`}
                                >
                                    {selectedAgentId === agent.id && (
                                        <div className="absolute top-6 right-6 text-blue-400 animate-zoom-in">
                                            <CheckCircle2 size={32} />
                                        </div>
                                    )}

                                    <div className={`w-20 h-20 rounded-3xl flex items-center justify-center mb-6 transition-all duration-500 ${selectedAgentId === agent.id ? 'bg-blue-500 text-white' : 'bg-slate-700/50 text-slate-400'
                                        }`}>
                                        <User size={40} />
                                    </div>

                                    <h3 className="text-3xl font-bold text-white mb-2">{agent.name}</h3>
                                    <div className="flex gap-3 mb-4">
                                        <span className="text-xs font-bold uppercase tracking-widest text-blue-400 bg-blue-500/10 px-3 py-1 rounded-full">
                                            {agent.gender}
                                        </span>
                                        <span className="text-xs font-bold uppercase tracking-widest text-slate-400 bg-slate-700/30 px-3 py-1 rounded-full">
                                            Age {agent.age}
                                        </span>
                                    </div>
                                    <p className="text-slate-400 leading-relaxed min-h-[80px]">
                                        {agent.description}
                                    </p>
                                </div>
                            ))}
                        </div>

                        <div className="flex flex-col items-center gap-4">
                            <button
                                onClick={handleRegister}
                                disabled={!selectedAgentId || loading}
                                className="w-full max-w-md bg-blue-600 hover:bg-blue-500 disabled:opacity-50 disabled:cursor-not-allowed text-white font-bold py-5 rounded-2xl shadow-xl transition-all active:scale-[0.98] flex items-center justify-center gap-3"
                            >
                                {loading ? (
                                    <>
                                        <Loader2 className="animate-spin" size={24} />
                                        <span>Linking Neural Pathways...</span>
                                    </>
                                ) : (
                                    <span>Establish Secure Link</span>
                                )}
                            </button>
                            <button
                                onClick={() => setStep(1)}
                                className="text-slate-500 hover:text-slate-300 text-sm font-medium transition-colors"
                            >
                                ← Go back to user details
                            </button>
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
};
