/**
 * User memory display component
 */
import React from 'react';
import { UserMemory } from '../../api/profile';

interface UserMemoryProps {
    memory: UserMemory;
}

export const UserMemoryView: React.FC<UserMemoryProps> = ({ memory }) => {
    const getStageColor = (stage: string) => {
        const colors: Record<string, string> = {
            stranger: 'text-gray-400',
            acquaintance: 'text-blue-400',
            friend: 'text-green-400',
            close_friend: 'text-purple-400',
            partner: 'text-pink-400',
        };
        return colors[stage] || 'text-gray-400';
    };

    return (
        <div className="bg-gray-800 rounded-lg p-6 space-y-6">
            <div>
                <h3 className="text-xl font-bold text-white mb-2">Relationship Status</h3>
                <p className={`text-lg font-medium ${getStageColor(memory.relationship_stage)}`}>
                    {memory.relationship_stage.replace('_', ' ').toUpperCase()}
                </p>
            </div>

            <div className="grid grid-cols-2 gap-4">
                <div>
                    <p className="text-gray-400 text-sm mb-1">Intimacy Level</p>
                    <div className="w-full bg-gray-700 rounded-full h-2">
                        <div
                            className="bg-pink-500 h-2 rounded-full"
                            style={{ width: `${memory.intimacy_level * 100}%` }}
                        ></div>
                    </div>
                    <p className="text-white text-sm mt-1">{(memory.intimacy_level * 100).toFixed(0)}%</p>
                </div>
                <div>
                    <p className="text-gray-400 text-sm mb-1">Trust Score</p>
                    <div className="w-full bg-gray-700 rounded-full h-2">
                        <div
                            className="bg-green-500 h-2 rounded-full"
                            style={{ width: `${memory.trust_score * 100}%` }}
                        ></div>
                    </div>
                    <p className="text-white text-sm mt-1">{(memory.trust_score * 100).toFixed(0)}%</p>
                </div>
            </div>

            {Object.keys(memory.likes).length > 0 && (
                <div>
                    <h4 className="text-white font-medium mb-2">What I Know You Like</h4>
                    <div className="flex flex-wrap gap-2">
                        {Object.keys(memory.likes).map((like) => (
                            <span key={like} className="bg-green-500/20 text-green-300 px-3 py-1 rounded-full text-sm">
                                {like}
                            </span>
                        ))}
                    </div>
                </div>
            )}

            {Object.keys(memory.dislikes).length > 0 && (
                <div>
                    <h4 className="text-white font-medium mb-2">What I Know You Dislike</h4>
                    <div className="flex flex-wrap gap-2">
                        {Object.keys(memory.dislikes).map((dislike) => (
                            <span key={dislike} className="bg-red-500/20 text-red-300 px-3 py-1 rounded-full text-sm">
                                {dislike}
                            </span>
                        ))}
                    </div>
                </div>
            )}

            {Object.keys(memory.traits).length > 0 && (
                <div>
                    <h4 className="text-white font-medium mb-2">Your Traits</h4>
                    <div className="flex flex-wrap gap-2">
                        {Object.keys(memory.traits).map((trait) => (
                            <span key={trait} className="bg-blue-500/20 text-blue-300 px-3 py-1 rounded-full text-sm">
                                {trait}
                            </span>
                        ))}
                    </div>
                </div>
            )}
        </div>
    );
};
