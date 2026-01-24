import * as React from 'react';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { authApi, LoginData } from '../../api/auth';
import { useAuthStore } from '../../store/authStore';
import { Lock, Mail, Loader2 } from 'lucide-react';

export const Login: React.FC = () => {
    const navigate = useNavigate();
    const login = useAuthStore((state) => state.login);

    const [formData, setFormData] = useState<LoginData>({
        email: '',
        password: '',
    });
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError('');
        setLoading(true);

        try {
            const response = await authApi.login(formData);
            login(response.access_token);
            navigate('/chat');
        } catch (err: any) {
            setError(err.response?.data?.detail || 'Login failed. Please check your credentials.');
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="min-h-screen w-full bg-telegram-bg flex items-center justify-center relative overflow-hidden px-4">
            {/* Background elements */}
            <div className="absolute top-[-10%] left-[-10%] w-[40%] h-[40%] bg-telegram-accent/10 rounded-full blur-[120px] pointer-events-none"></div>
            <div className="absolute bottom-[-10%] right-[-10%] w-[40%] h-[40%] bg-purple-500/10 rounded-full blur-[120px] pointer-events-none"></div>

            <div className="max-w-md w-full bg-telegram-sidebar/40 backdrop-blur-2xl border border-white/5 rounded-[32px] p-8 md:p-10 shadow-2xl animate-bubble-in">
                <div className="flex flex-col items-center mb-10">
                    <div className="w-16 h-16 bg-telegram-accent rounded-2xl flex items-center justify-center shadow-lg shadow-telegram-accent/20 mb-6 group transition-transform hover:scale-105 duration-300">
                        <Lock className="text-white" size={32} />
                    </div>
                    <h2 className="text-3xl font-bold text-white tracking-tight">Welcome Back</h2>
                    <p className="text-gray-400 mt-2 text-sm">Experience the future of AI companionship</p>
                </div>

                {error && (
                    <div className="bg-red-500/10 border border-red-500/20 text-red-400 px-4 py-3 rounded-2xl mb-6 text-sm flex items-center gap-2 animate-pulse">
                        <div className="w-1 h-4 bg-red-500 rounded-full"></div>
                        {error}
                    </div>
                )}

                <form onSubmit={handleSubmit} className="space-y-6">
                    <div className="space-y-2">
                        <label className="block text-gray-400 text-xs font-semibold uppercase tracking-wider ml-1">Email Address</label>
                        <div className="relative group">
                            <Mail className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500 group-focus-within:text-telegram-accent transition-colors" size={20} />
                            <input
                                type="email"
                                required
                                value={formData.email}
                                onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                                placeholder="name@example.com"
                                className="w-full pl-12 pr-4 py-4 bg-telegram-bg/50 border border-white/10 rounded-2xl text-white placeholder-gray-600 focus:outline-none focus:border-telegram-accent focus:ring-1 focus:ring-telegram-accent/20 transition-all"
                            />
                        </div>
                    </div>

                    <div className="space-y-2">
                        <label className="block text-gray-400 text-xs font-semibold uppercase tracking-wider ml-1">Password</label>
                        <div className="relative group">
                            <Lock className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500 group-focus-within:text-telegram-accent transition-colors" size={20} />
                            <input
                                type="password"
                                required
                                value={formData.password}
                                onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                                placeholder="••••••••"
                                className="w-full pl-12 pr-4 py-4 bg-telegram-bg/50 border border-white/10 rounded-2xl text-white placeholder-gray-600 focus:outline-none focus:border-telegram-accent focus:ring-1 focus:ring-telegram-accent/20 transition-all"
                            />
                        </div>
                    </div>

                    <button
                        type="submit"
                        disabled={loading}
                        className="w-full bg-telegram-accent hover:bg-blue-500 text-white font-bold py-4 rounded-2xl shadow-lg shadow-telegram-accent/20 transition-all active:scale-[0.98] disabled:opacity-50 flex items-center justify-center gap-2"
                    >
                        {loading ? (
                            <>
                                <Loader2 className="animate-spin" size={20} />
                                Logging in...
                            </>
                        ) : 'Login'}
                    </button>
                </form>

                <div className="mt-10 pt-8 border-t border-white/5 flex flex-col items-center">
                    <p className="text-gray-400 text-sm">
                        Don't have an account?
                    </p>
                    <button
                        onClick={() => navigate('/register')}
                        className="mt-2 text-telegram-accent font-semibold hover:text-blue-400 transition-colors"
                    >
                        Create an account
                    </button>
                </div>
            </div>
        </div>
    );
};
