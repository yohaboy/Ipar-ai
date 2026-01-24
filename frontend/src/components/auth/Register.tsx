/**
 * Registration component with age validation
 */
import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { authApi, RegisterData } from '../../api/auth';
import { useAuthStore } from '../../store/authStore';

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
            setError(err.response?.data?.detail || 'Registration failed');
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-gray-900 to-gray-800 px-4">
            <div className="max-w-md w-full bg-gray-800 rounded-lg shadow-xl p-8">
                <h2 className="text-3xl font-bold text-white mb-6 text-center">Create Account</h2>

                {error && (
                    <div className="bg-red-500/20 border border-red-500 text-red-200 px-4 py-3 rounded mb-4">
                        {error}
                    </div>
                )}

                <form onSubmit={handleSubmit} className="space-y-4">
                    {/* Email */}
                    <div>
                        <label className="block text-gray-300 text-sm font-medium mb-2">Email</label>
                        <input
                            type="email"
                            required
                            value={formData.email}
                            onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                            className="w-full px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-primary-500"
                        />
                    </div>

                    {/* Password */}
                    <div>
                        <label className="block text-gray-300 text-sm font-medium mb-2">Password</label>
                        <input
                            type="password"
                            required
                            minLength={8}
                            value={formData.password}
                            onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                            className="w-full px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-primary-500"
                        />
                    </div>

                    {/* Your Age */}
                    <div>
                        <label className="block text-gray-300 text-sm font-medium mb-2">Your Age (18+)</label>
                        <input
                            type="number"
                            required
                            min={18}
                            value={formData.age}
                            onChange={(e) => setFormData({ ...formData, age: parseInt(e.target.value) })}
                            className="w-full px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-primary-500"
                        />
                    </div>

                    {/* AI Gender */}
                    <div>
                        <label className="block text-gray-300 text-sm font-medium mb-2">AI Gender</label>
                        <div className="flex gap-4">
                            <label className="flex items-center">
                                <input
                                    type="radio"
                                    value="female"
                                    checked={formData.ai_gender === 'female'}
                                    onChange={(e) => setFormData({ ...formData, ai_gender: e.target.value as 'male' | 'female' })}
                                    className="mr-2"
                                />
                                <span className="text-white">Female</span>
                            </label>
                            <label className="flex items-center">
                                <input
                                    type="radio"
                                    value="male"
                                    checked={formData.ai_gender === 'male'}
                                    onChange={(e) => setFormData({ ...formData, ai_gender: e.target.value as 'male' | 'female' })}
                                    className="mr-2"
                                />
                                <span className="text-white">Male</span>
                            </label>
                        </div>
                    </div>

                    {/* AI Name */}
                    <div>
                        <label className="block text-gray-300 text-sm font-medium mb-2">AI Name</label>
                        <input
                            type="text"
                            required
                            value={formData.ai_name}
                            onChange={(e) => setFormData({ ...formData, ai_name: e.target.value })}
                            className="w-full px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-primary-500"
                            placeholder="Choose a name for your AI"
                        />
                    </div>

                    {/* AI Age */}
                    <div>
                        <label className="block text-gray-300 text-sm font-medium mb-2">AI Age (18+)</label>
                        <input
                            type="number"
                            required
                            min={18}
                            max={100}
                            value={formData.ai_age}
                            onChange={(e) => setFormData({ ...formData, ai_age: parseInt(e.target.value) })}
                            className="w-full px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-primary-500"
                        />
                    </div>

                    <button
                        type="submit"
                        disabled={loading}
                        className="w-full bg-primary-600 hover:bg-primary-700 text-white font-medium py-3 rounded-lg transition-colors disabled:opacity-50"
                    >
                        {loading ? 'Creating Account...' : 'Create Account'}
                    </button>
                </form>

                <p className="text-gray-400 text-center mt-4">
                    Already have an account?{' '}
                    <button onClick={() => navigate('/login')} className="text-primary-400 hover:underline">
                        Login
                    </button>
                </p>
            </div>
        </div>
    );
};
