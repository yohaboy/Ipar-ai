/**
 * Online status component
 */
import * as React from 'react';
import { Search, MoreVertical, Phone, Video } from 'lucide-react';

interface OnlineStatusProps {
    aiName: string;
    isOnline: boolean;
    statusText?: string;
}

export const OnlineStatus: React.FC<OnlineStatusProps> = ({ aiName, isOnline, statusText }: OnlineStatusProps) => {
    return (
        <div className="h-16 bg-telegram-sidebar/80 backdrop-blur-md border-b border-white/5 flex items-center justify-between px-4 sticky top-0 z-10">
            <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-full bg-telegram-accent flex items-center justify-center text-white font-bold">
                    {aiName[0]}
                </div>
                <div className="flex flex-col">
                    <h2 className="text-[15px] font-semibold text-white leading-tight">{aiName}</h2>
                    <span className="text-[13px] text-telegram-accent leading-tight">
                        {statusText || (isOnline ? 'online' : 'offline')}
                    </span>
                </div>
            </div>


            <div className="flex items-center gap-4 text-gray-400">
                <Search size={21} className="cursor-pointer hover:text-white transition-colors" />
                <Phone size={21} className="cursor-pointer hover:text-white transition-colors" />
                <Video size={22} className="cursor-pointer hover:text-white transition-colors" />
                <MoreVertical size={21} className="cursor-pointer hover:text-white transition-colors" />
            </div>
        </div>
    );
};
