import * as React from 'react';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { authApi } from '../../api/auth';
import { useAuthStore } from '../../store/authStore';
import { Mail, Lock, Loader2, Sparkles, LogIn } from 'lucide-react';

export const Login: React.FC = () => {
    const navigate = useNavigate();
    const login = useAuthStore((state) => state.login);

    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError('');
        setLoading(true);

        try {
            const response = await authApi.login({ email, password });
            login(response.data.access_token);
            navigate('/chat');
        } catch (err: any) {
            setError(err.response?.data?.detail || 'Invalid credentials.');
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="min-h-screen w-full bg-[#0f172a] flex items-center justify-center relative overflow-hidden px-4 font-['Outfit']">
            {/* Ambient Background */}
            <div className="absolute top-0 left-0 w-full h-full bg-[radial-gradient(circle_at_50%_0%,_rgba(51,144,236,0.1),_transparent_50%)]"></div>
            <div className="absolute -top-[20%] -left-[10%] w-[60%] h-[60%] bg-blue-600/10 rounded-full blur-[140px]"></div>

            <div className="max-w-md w-full z-10">
                <div className="text-center mb-12 animate-fade-in animate-slide-in-bottom">
                    <div className="w-20 h-20 bg-blue-600 rounded-[28px] mx-auto flex items-center justify-center shadow-2xl shadow-blue-500/20 mb-8 border border-white/10 group hover:rotate-12 transition-transform duration-500">
                        <Sparkles className="text-white" size={36} />
                    </div>
                    <h1 className="text-4xl font-bold text-white tracking-tight mb-3">Welcome Back</h1>
                    <p className="text-slate-400">Establish your secure bi-directional link.</p>
                </div>

                {error && (
                    <div className="bg-red-500/10 border border-red-500/20 text-red-400 px-6 py-4 rounded-2xl mb-8 flex items-center gap-3 animate-shake">
                        <div className="w-1 h-5 bg-red-500 rounded-full"></div>
                        <span className="text-sm font-medium">{error}</span>
                    </div>
                )}

                <form onSubmit={handleSubmit} className="space-y-5 animate-fade-in animate-slide-in-bottom">
                    <div className="space-y-2">
                        <label className="text-slate-400 text-sm font-semibold ml-2">Email Address</label>
                        <div className="relative group">
                            <Mail className="absolute left-5 top-1/2 -translate-y-1/2 text-slate-500 group-focus-within:text-blue-400 transition-colors" size={20} />
                            <input
                                type="email"
                                required
                                value={email}
                                onChange={(e) => setEmail(e.target.value)}
                                placeholder="name@example.com"
                                className="w-full pl-14 pr-6 py-4 bg-slate-800/40 backdrop-blur-xl border border-white/5 rounded-2xl text-white placeholder-slate-600 focus:outline-none focus:border-blue-500/50 transition-all shadow-xl"
                            />
                        </div>
                    </div>

                    <div className="space-y-2">
                        <label className="text-slate-400 text-sm font-semibold ml-2">Password</label>
                        <div className="relative group">
                            <Lock className="absolute left-5 top-1/2 -translate-y-1/2 text-slate-500 group-focus-within:text-blue-400 transition-colors" size={20} />
                            <input
                                type="password"
                                required
                                value={password}
                                onChange={(e) => setPassword(e.target.value)}
                                placeholder="••••••••"
                                className="w-full pl-14 pr-6 py-4 bg-slate-800/40 backdrop-blur-xl border border-white/5 rounded-2xl text-white placeholder-slate-600 focus:outline-none focus:border-blue-500/50 transition-all shadow-xl"
                            />
                        </div>
                    </div>

                    <button
                        type="submit"
                        disabled={loading}
                        className="w-full bg-blue-600 hover:bg-blue-500 text-white font-bold py-5 rounded-2xl shadow-xl shadow-blue-500/10 transition-all active:scale-[0.98] mt-4 flex items-center justify-center gap-3 disabled:opacity-50"
                    >
                        {loading ? <Loader2 className="animate-spin" size={24} /> : <><LogIn size={20} /> Authorize Access</>}
                    </button>

                    <div className="pt-8 text-center border-t border-white/5 mt-8">
                        <p className="text-slate-500 text-sm">
                            New to Intelligence? <button onClick={() => navigate('/register')} className="text-blue-400 font-semibold hover:underline">Establish Account</button>
                        </p>
                    </div>
                </form>
            </div>
        </div>
    );
};
