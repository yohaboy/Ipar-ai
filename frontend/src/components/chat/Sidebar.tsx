import React from 'react';
import { Search, Menu, MessageSquare, User, Settings, LogOut } from 'lucide-react';
import { useAuthStore } from '../../store/authStore';
import { useNavigate } from 'react-router-dom';

interface SidebarProps {
    currentChatName: string;
}

export const Sidebar: React.FC<SidebarProps> = ({ currentChatName }) => {
    const { logout } = useAuthStore();
    const navigate = useNavigate();

    return (
        <div className="w-80 h-full bg-telegram-sidebar border-r border-white/5 flex flex-col animate-sidebar-in">
            {/* Header */}
            <div className="p-4 flex items-center gap-4">
                <Menu className="text-gray-400 cursor-pointer hover:text-white transition-colors" size={24} />
                <div className="flex-1 bg-telegram-hover rounded-xl px-3 py-1.5 flex items-center gap-2 border border-white/5 shadow-inner">
                    <Search size={18} className="text-gray-500" />
                    <input
                        type="text"
                        placeholder="Search"
                        className="bg-transparent border-none text-sm text-white focus:ring-0 placeholder-gray-500 w-full"
                    />
                </div>
            </div>

            {/* Chat List */}
            <div className="flex-1 overflow-y-auto">
                <div
                    className="p-3 mx-2 rounded-xl bg-telegram-accent flex items-center gap-3 cursor-pointer group shadow-lg shadow-telegram-accent/20"
                >
                    <div className="w-12 h-12 rounded-full bg-white/20 flex items-center justify-center text-white font-bold text-lg">
                        {currentChatName[0]}
                    </div>
                    <div className="flex-1 min-w-0">
                        <div className="flex items-center justify-between">
                            <h3 className="text-white font-medium truncate">{currentChatName}</h3>
                            <span className="text-xs text-white/70">17:15</span>
                        </div>
                        <p className="text-sm text-white/80 truncate">Hey! 👋 What's up?</p>
                    </div>
                </div>

                {/* Additional static chats for feel */}
                <div className="p-3 mx-2 mt-1 rounded-xl hover:bg-telegram-hover flex items-center gap-3 cursor-pointer group transition-all">
                    <div className="w-12 h-12 rounded-full bg-orange-500/20 flex items-center justify-center text-orange-500 font-bold text-lg">
                        S
                    </div>
                    <div className="flex-1 min-w-0">
                        <div className="flex items-center justify-between">
                            <h3 className="text-gray-200 font-medium truncate">Saved Messages</h3>
                            <span className="text-xs text-gray-500">12:30</span>
                        </div>
                        <p className="text-sm text-gray-500 truncate">Image.jpg</p>
                    </div>
                </div>
            </div>

            {/* Footer Actions */}
            <div className="p-2 border-t border-white/5 grid grid-cols-4 gap-1">
                <button
                    onClick={() => navigate('/pages/chat')}
                    className="flex flex-col items-center gap-1 p-2 text-telegram-accent hover:bg-telegram-hover rounded-lg transition-all"
                >
                    <MessageSquare size={20} />
                    <span className="text-[10px]">Chats</span>
                </button>
                <button
                    onClick={() => navigate('/profile')}
                    className="flex flex-col items-center gap-1 p-2 text-gray-500 hover:bg-telegram-hover rounded-lg transition-all"
                >
                    <User size={20} />
                    <span className="text-[10px]">Profile</span>
                </button>
                <button className="flex flex-col items-center gap-1 p-2 text-gray-500 hover:bg-telegram-hover rounded-lg transition-all">
                    <Settings size={20} />
                    <span className="text-[10px]">Settings</span>
                </button>
                <button
                    onClick={() => {
                        logout();
                        navigate('/login');
                    }}
                    className="flex flex-col items-center gap-1 p-2 text-red-400/70 hover:bg-red-500/10 rounded-lg transition-all"
                >
                    <LogOut size={20} />
                    <span className="text-[10px]">Logout</span>
                </button>
            </div>
        </div>
    );
};
