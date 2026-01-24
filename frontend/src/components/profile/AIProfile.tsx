/**
 * AI Profile display component
 */
import React from 'react';
import { AIProfile } from '../../api/profile';

interface AIProfileProps {
    profile: AIProfile;
}

export const AIProfileView: React.FC<AIProfileProps> = ({ profile }) => {
    return (
        <div className="bg-gray-800 rounded-lg p-6 space-y-4">
            <div className="flex items-center gap-4">
                <div className="w-16 h-16 bg-gradient-to-br from-primary-500 to-primary-700 rounded-full flex items-center justify-center text-white text-2xl font-bold">
                    {profile.name.charAt(0).toUpperCase()}
                </div>
                <div>
                    <h2 className="text-2xl font-bold text-white">{profile.name}</h2>
                    <p className="text-gray-400">{profile.age} years old • {profile.gender}</p>
                </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
                <div>
                    <p className="text-gray-400 text-sm">Personality</p>
                    <p className="text-white">{profile.personality_archetype}</p>
                </div>
                <div>
                    <p className="text-gray-400 text-sm">Humor Style</p>
                    <p className="text-white">{profile.humor_style}</p>
                </div>
                <div>
                    <p className="text-gray-400 text-sm">Affection Level</p>
                    <div className="w-full bg-gray-700 rounded-full h-2 mt-1">
                        <div
                            className="bg-primary-500 h-2 rounded-full"
                            style={{ width: `${profile.affection_level * 100}%` }}
                        ></div>
                    </div>
                </div>
                <div>
                    <p className="text-gray-400 text-sm">Playfulness</p>
                    <div className="w-full bg-gray-700 rounded-full h-2 mt-1">
                        <div
                            className="bg-primary-500 h-2 rounded-full"
                            style={{ width: `${profile.playfulness * 100}%` }}
                        ></div>
                    </div>
                </div>
            </div>
        </div>
    );
};
