import * as React from 'react';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { authApi, RegisterData } from '../../api/auth';
import { useAuthStore } from '../../store/authStore';
import { UserPlus, Mail, Lock, User, Sparkles, Loader2, Calendar } from 'lucide-react';

export const Register: React.FC = () => {
    const navigate = useNavigate();
    const login = useAuthStore((state) => state.login);

    const [formData, setFormData] = useState<RegisterData>({
        email: '',
        password: '',
        age: 18,
        ai_gender: 'female',
        ai_name: '',
        ai_age: 18,
    });
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError('');
        setLoading(true);

        try {
            const response = await authApi.register(formData);
            login(response.access_token);
            navigate('/chat');
        } catch (err: any) {
            setError(err.response?.data?.detail || 'Registration failed. Please check your details.');
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="min-h-screen w-full bg-telegram-bg flex items-center justify-center relative overflow-hidden px-4 py-12">
            {/* Background elements */}
            <div className="absolute top-[-10%] right-[-10%] w-[40%] h-[40%] bg-telegram-accent/10 rounded-full blur-[120px] pointer-events-none"></div>
            <div className="absolute bottom-[-10%] left-[-10%] w-[40%] h-[40%] bg-purple-500/10 rounded-full blur-[120px] pointer-events-none"></div>

            <div className="max-w-2xl w-full bg-telegram-sidebar/40 backdrop-blur-2xl border border-white/5 rounded-[32px] p-8 md:p-10 shadow-2xl animate-bubble-in">
                <div className="flex flex-col items-center mb-10">
                    <div className="w-16 h-16 bg-telegram-accent rounded-2xl flex items-center justify-center shadow-lg shadow-telegram-accent/20 mb-6 transition-transform hover:scale-105 duration-300">
                        <UserPlus className="text-white" size={32} />
                    </div>
                    <h2 className="text-3xl font-bold text-white tracking-tight text-center">Join the Future</h2>
                    <p className="text-gray-400 mt-2 text-sm text-center">Create your profile and meet your AI companion</p>
                </div>

                {error && (
                    <div className="bg-red-500/10 border border-red-500/20 text-red-400 px-4 py-3 rounded-2xl mb-8 text-sm flex items-center gap-2 animate-pulse">
                        <div className="w-1 h-4 bg-red-500 rounded-full"></div>
                        {error}
                    </div>
                )}

                <form onSubmit={handleSubmit} className="grid grid-cols-1 md:grid-cols-2 gap-8">
                    {/* Left Column: User Info */}
                    <div className="space-y-6">
                        <h3 className="text-gray-400 text-xs font-bold uppercase tracking-widest flex items-center gap-2 mb-4">
                            <User size={14} /> Your Information
                        </h3>

                        <div className="space-y-2">
                            <label className="text-gray-500 text-xs font-semibold ml-1">Email Address</label>
                            <div className="relative group">
                                <Mail className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500 group-focus-within:text-telegram-accent transition-colors" size={18} />
                                <input
                                    type="email"
                                    required
                                    value={formData.email}
                                    onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                                    className="w-full pl-12 pr-4 py-3.5 bg-telegram-bg/50 border border-white/10 rounded-2xl text-white placeholder-gray-600 focus:outline-none focus:border-telegram-accent transition-all"
                                />
                            </div>
                        </div>

                        <div className="space-y-2">
                            <label className="text-gray-500 text-xs font-semibold ml-1">Password</label>
                            <div className="relative group">
                                <Lock className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500 group-focus-within:text-telegram-accent transition-colors" size={18} />
                                <input
                                    type="password"
                                    required
                                    minLength={8}
                                    value={formData.password}
                                    onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                                    className="w-full pl-12 pr-4 py-3.5 bg-telegram-bg/50 border border-white/10 rounded-2xl text-white placeholder-gray-600 focus:outline-none focus:border-telegram-accent transition-all"
                                />
                            </div>
                        </div>

                        <div className="space-y-2">
                            <label className="text-gray-500 text-xs font-semibold ml-1">Your Age (18+)</label>
                            <div className="relative group">
                                <Calendar className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500 group-focus-within:text-telegram-accent transition-colors" size={18} />
                                <input
                                    type="number"
                                    required
                                    min={18}
                                    value={formData.age}
                                    onChange={(e) => setFormData({ ...formData, age: parseInt(e.target.value) })}
                                    className="w-full pl-12 pr-4 py-3.5 bg-telegram-bg/50 border border-white/10 rounded-2xl text-white focus:outline-none focus:border-telegram-accent transition-all"
                                />
                            </div>
                        </div>
                    </div>

                    {/* Right Column: AI Info */}
                    <div className="space-y-6">
                        <h3 className="text-gray-400 text-xs font-bold uppercase tracking-widest flex items-center gap-2 mb-4">
                            <Sparkles size={14} className="text-yellow-500" /> AI Personality
                        </h3>

                        <div className="space-y-2">
                            <label className="text-gray-500 text-xs font-semibold ml-1">Initial AI Gender</label>
                            <div className="flex bg-telegram-bg/50 p-1.5 rounded-2xl border border-white/10">
                                <button
                                    type="button"
                                    onClick={() => setFormData({ ...formData, ai_gender: 'female' })}
                                    className={`flex-1 py-2 text-sm font-medium rounded-xl transition-all ${formData.ai_gender === 'female' ? 'bg-telegram-accent text-white shadow-md' : 'text-gray-500 hover:text-gray-300'}`}
                                >
                                    Female
                                </button>
                                <button
                                    type="button"
                                    onClick={() => setFormData({ ...formData, ai_gender: 'male' })}
                                    className={`flex-1 py-2 text-sm font-medium rounded-xl transition-all ${formData.ai_gender === 'male' ? 'bg-telegram-accent text-white shadow-md' : 'text-gray-500 hover:text-gray-300'}`}
                                >
                                    Male
                                </button>
                            </div>
                        </div>

                        <div className="space-y-2">
                            <label className="text-gray-500 text-xs font-semibold ml-1">Custom Name</label>
                            <div className="relative group">
                                <Sparkles className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500 group-focus-within:text-telegram-accent transition-colors" size={18} />
                                <input
                                    type="text"
                                    required
                                    value={formData.ai_name}
                                    onChange={(e) => setFormData({ ...formData, ai_name: e.target.value })}
                                    placeholder="e.g. Lauren"
                                    className="w-full pl-12 pr-4 py-3.5 bg-telegram-bg/50 border border-white/10 rounded-2xl text-white placeholder-gray-600 focus:outline-none focus:border-telegram-accent transition-all"
                                />
                            </div>
                        </div>

                        <div className="space-y-2">
                            <label className="text-gray-500 text-xs font-semibold ml-1">AI Age (18+)</label>
                            <div className="relative group">
                                <Calendar className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-500 group-focus-within:text-telegram-accent transition-colors" size={18} />
                                <input
                                    type="number"
                                    required
                                    min={18}
                                    value={formData.ai_age}
                                    onChange={(e) => setFormData({ ...formData, ai_age: parseInt(e.target.value) })}
                                    className="w-full pl-12 pr-4 py-3.5 bg-telegram-bg/50 border border-white/10 rounded-2xl text-white focus:outline-none focus:border-telegram-accent transition-all"
                                />
                            </div>
                        </div>
                    </div>

                    <div className="md:col-span-2 mt-4">
                        <button
                            type="submit"
                            disabled={loading}
                            className="w-full bg-telegram-accent hover:bg-blue-500 text-white font-bold py-4 rounded-2xl shadow-lg shadow-telegram-accent/20 transition-all active:scale-[0.98] disabled:opacity-50 flex items-center justify-center gap-2"
                        >
                            {loading ? (
                                <>
                                    <Loader2 className="animate-spin" size={20} />
                                    Creating Profile...
                                </>
                            ) : 'Begin Experience'}
                        </button>

                        <div className="mt-8 pt-8 border-t border-white/5 flex flex-col items-center">
                            <p className="text-gray-400 text-sm">
                                Already have an account?
                            </p>
                            <button
                                onClick={() => navigate('/login')}
                                className="mt-2 text-telegram-accent font-semibold hover:text-blue-400 transition-colors"
                            >
                                Sign in here
                            </button>
                        </div>
                    </div>
                </form>
            </div>
        </div>
    );
};
