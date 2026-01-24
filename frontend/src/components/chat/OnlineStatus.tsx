/**
 * Online status component
 */
import React from 'react';

interface OnlineStatusProps {
    aiName: string;
    isOnline?: boolean;
}

export const OnlineStatus: React.FC<OnlineStatusProps> = ({ aiName, isOnline = true }) => {
    return (
        <div className="flex items-center gap-3 p-4 bg-gray-800 border-b border-gray-700">
            <div className="relative">
                <div className="w-10 h-10 bg-gradient-to-br from-primary-500 to-primary-700 rounded-full flex items-center justify-center text-white font-semibold">
                    {aiName.charAt(0).toUpperCase()}
                </div>
                {isOnline && (
                    <div className="absolute bottom-0 right-0 w-3 h-3 bg-green-500 border-2 border-gray-800 rounded-full"></div>
                )}
            </div>
            <div>
                <h3 className="text-white font-medium">{aiName}</h3>
                <p className="text-sm text-gray-400">{isOnline ? 'Online' : 'Offline'}</p>
            </div>
        </div>
    );
};
