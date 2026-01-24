/**
 * Profile page
 */
import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AIProfileView } from '../components/profile/AIProfile';
import { UserMemoryView } from '../components/profile/UserMemory';
import { profileApi } from '../api/profile';
import { useProfileStore } from '../store/profileStore';

export const ProfilePage: React.FC = () => {
    const navigate = useNavigate();
    const { aiProfile, userMemory, setAIProfile, setUserMemory } = useProfileStore();
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const loadData = async () => {
            try {
                const [profile, memory] = await Promise.all([
                    profileApi.getAIProfile(),
                    profileApi.getUserMemory(),
                ]);
                setAIProfile(profile);
                setUserMemory(memory);
            } catch (error) {
                console.error('Failed to load profile data:', error);
            } finally {
                setLoading(false);
            }
        };

        loadData();
    }, [setAIProfile, setUserMemory]);

    if (loading) {
        return (
            <div className="min-h-screen bg-gray-900 flex items-center justify-center">
                <div className="text-white text-xl">Loading...</div>
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-gray-900 py-8 px-4">
            <div className="max-w-4xl mx-auto space-y-6">
                <div className="flex justify-between items-center">
                    <h1 className="text-3xl font-bold text-white">Profile</h1>
                    <button
                        onClick={() => navigate('/chat')}
                        className="bg-primary-600 hover:bg-primary-700 text-white px-4 py-2 rounded-lg transition-colors"
                    >
                        Back to Chat
                    </button>
                </div>

                {aiProfile && <AIProfileView profile={aiProfile} />}
                {userMemory && <UserMemoryView memory={userMemory} />}
            </div>
        </div>
    );
};
