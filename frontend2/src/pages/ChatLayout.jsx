import React, { useState, useEffect } from 'react';
import { Outlet, useNavigate, useParams, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import apiClient from '../api/client';
import {
  MessageSquare, Users, Settings, LogOut, Search, Plus,
  Menu, X, Bell, MoreVertical, ShieldCheck, User as UserIcon
} from 'lucide-react';
import CreateGroupModal from '../components/chat/CreateGroupModal';

const ChatLayout = () => {
  const [chats, setChats] = useState([]);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const { user, logout } = useAuth();
  const { chatId } = useParams();
  const navigate = useNavigate();

  const fetchChats = async () => {
    try {
      const res = await apiClient.get('/chats');
      setChats(res.data);
    } catch (err) {
      console.error("Failed to fetch chats", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchChats();
  }, [chatId]);

  const handleCreateSuccess = (newChat) => {
    fetchChats();
    navigate(`/chat/${newChat.id}`);
  };

  const toggleSidebar = () => setSidebarOpen(!sidebarOpen);

  return (
    <div className="layout-container">
      {/* Sidebar */}
      <aside className={`sidebar glass ${sidebarOpen ? 'open' : 'closed'}`}>
        <div className="sidebar-header">
          <div className="sidebar-logo">
            <div className="logo-icon">AI</div>
            <span>Companion</span>
          </div>
          <button className="icon-btn" onClick={() => setSidebarOpen(false)}>
            <X size={20} />
          </button>
        </div>

        <div className="sidebar-actions">
          <div className="search-bar">
            <Search size={18} />
            <input type="text" placeholder="Search chats..." />
          </div>
        </div>

        <nav className="chat-list premium-scroll">
          <div className="section-label">Direct Messages</div>
          {chats.filter(c => c.chat_type === 'personal').map(chat => (
            <Link
              key={chat.id}
              to={`/chat/${chat.id}`}
              className={`chat-item ${chatId === String(chat.id) ? 'active' : ''}`}
            >
              <div className="chat-avatar">
                {chat.title[10]}
              </div>
              <div className="chat-info">
                <div className="chat-top">
                  <span className="chat-name">{chat.title.split('Chat with ')[1]}</span>
                  <span className="chat-time">
                    {new Date(chat.last_message_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                  </span>
                </div>
                <p className="chat-preview">Click to open conversation</p>
              </div>
            </Link>
          ))}

          <div className="section-label mt-20">Support Groups</div>
          {chats.filter(c => c.chat_type === 'group').map(chat => (
            <Link
              key={chat.id}
              to={`/chat/${chat.id}`}
              className={`chat-item group ${chatId === String(chat.id) ? 'active' : ''}`}
            >
              <div className="chat-avatar group">
                <Users size={18} />
              </div>
              <div className="chat-info">
                <div className="chat-top">
                  <span className="chat-name">{chat.title}</span>
                  <span className="chat-time">
                    {new Date(chat.last_message_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                  </span>
                </div>
                <p className="chat-preview">Group interaction</p>
              </div>
            </Link>
          ))}

          {chats.length === 0 && !loading && (
            <div className="empty-state">
              <p>No chats yet</p>
            </div>
          )}
        </nav>

        <div className="sidebar-footer">
          <div className="user-profile">
            <div className="u-avatar">
              <UserIcon size={20} />
            </div>
            <div className="u-info">
              <span className="u-name">{user?.email.split('@')[0]}</span>
              <span className="u-status">
                <ShieldCheck size={12} /> Verified
              </span>
            </div>
            <button className="logout-btn" onClick={logout} title="Logout">
              <LogOut size={18} />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="main-content">
        {!sidebarOpen && (
          <button className="menu-trigger glass" onClick={() => setSidebarOpen(true)}>
            <Menu size={24} />
          </button>
        )}
        <Outlet />
      </main>

      <CreateGroupModal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        onSuccess={handleCreateSuccess}
      />

      <style dangerouslySetInnerHTML={{
        __html: `
        .layout-container {
          display: flex;
          height: 100vh;
          width: 100vw;
          background: var(--bg-main);
          overflow: hidden;
        }

        .sidebar {
          width: 320px;
          height: 100%;
          display: flex;
          flex-direction: column;
          border-right: 1px solid var(--border);
          transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1), margin 0.3s;
          z-index: 100;
        }

        .sidebar.closed {
          transform: translateX(-100%);
          margin-right: -320px;
        }

        .sidebar-header {
          padding: 24px;
          display: flex;
          align-items: center;
          justify-content: space-between;
        }

        .sidebar-logo {
          display: flex;
          align-items: center;
          gap: 12px;
          font-family: 'Outfit', sans-serif;
          font-weight: 700;
          font-size: 18px;
          letter-spacing: -0.5px;
        }

        .logo-icon {
          width: 32px;
          height: 32px;
          background: var(--primary);
          border-radius: 8px;
          display: flex;
          align-items: center;
          justify-content: center;
          color: white;
          font-size: 14px;
        }

        .icon-btn {
          color: var(--text-muted);
          padding: 8px;
          border-radius: 10px;
        }

        .icon-btn:hover {
          background: var(--bg-accent);
          color: var(--text-main);
        }

        .sidebar-actions {
          padding: 0 24px 20px;
          display: flex;
          gap: 12px;
        }

        .search-bar {
          flex: 1;
          height: 44px;
          background: var(--bg-card);
          border-radius: 12px;
          display: flex;
          align-items: center;
          padding: 0 12px;
          color: var(--text-dim);
          border: 1px solid var(--border);
        }

        .search-bar input {
          width: 100%;
          padding-left: 10px;
          font-size: 14px;
        }

        .create-btn {
          width: 44px;
          height: 44px;
          background: var(--primary);
          color: white;
          border-radius: 12px;
          display: flex;
          align-items: center;
          justify-content: center;
          box-shadow: 0 4px 12px var(--primary-glow);
        }

        .chat-list {
          flex: 1;
          overflow-y: auto;
          padding: 0 12px;
        }

        .section-label {
          padding: 24px 12px 12px;
          font-size: 11px;
          text-transform: uppercase;
          letter-spacing: 1px;
          color: var(--text-dim);
          font-weight: 700;
        }

        .chat-item {
          display: flex;
          align-items: center;
          gap: 12px;
          padding: 12px;
          border-radius: 16px;
          text-decoration: none;
          color: inherit;
          margin-bottom: 4px;
          transition: var(--transition);
        }

        .chat-item:hover {
          background: var(--bg-accent);
        }

        .chat-item.active {
          background: rgba(99, 102, 241, 0.1);
          border: 1px solid rgba(99, 102, 241, 0.15);
        }

        .chat-avatar {
          width: 48px;
          height: 48px;
          border-radius: 16px;
          background: linear-gradient(135deg, #6366f1, #a855f7);
          display: flex;
          align-items: center;
          justify-content: center;
          color: white;
          font-weight: 700;
          font-size: 18px;
          flex-shrink: 0;
        }

        .chat-avatar.group {
          background: linear-gradient(135deg, #f59e0b, #ef4444);
        }

        .chat-info {
          flex: 1;
          min-width: 0;
        }

        .chat-top {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 4px;
        }

        .chat-name {
          font-weight: 600;
          font-size: 15px;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }

        .chat-time {
          font-size: 11px;
          color: var(--text-dim);
        }

        .chat-preview {
          font-size: 13px;
          color: var(--text-muted);
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }

        .sidebar-footer {
          padding: 20px;
          border-top: 1px solid var(--border);
        }

        .user-profile {
          display: flex;
          align-items: center;
          gap: 12px;
          padding: 12px;
          background: var(--bg-card);
          border-radius: 16px;
          border: 1px solid var(--border);
        }

        .u-avatar {
          width: 40px;
          height: 40px;
          background: var(--bg-accent);
          border-radius: 10px;
          display: flex;
          align-items: center;
          justify-content: center;
          color: var(--text-muted);
        }

        .u-info {
          flex: 1;
          display: flex;
          flex-direction: column;
        }

        .u-name {
          font-size: 14px;
          font-weight: 600;
        }

        .u-status {
          font-size: 11px;
          color: var(--success);
          display: flex;
          align-items: center;
          gap: 4px;
        }

        .logout-btn {
          color: var(--text-dim);
          padding: 4px;
        }

        .logout-btn:hover {
          color: var(--error);
        }

        .main-content {
          flex: 1;
          height: 100%;
          position: relative;
          background: #0d0f13;
        }

        .menu-trigger {
          position: absolute;
          top: 20px;
          left: 20px;
          z-index: 50;
          width: 48px;
          height: 48px;
          border-radius: 14px;
          display: flex;
          align-items: center;
          justify-content: center;
          color: var(--text-main);
          box-shadow: var(--shadow-md);
        }

        .mt-20 { margin-top: 20px; }

        @media (max-width: 768px) {
          .sidebar {
            position: absolute;
          }
          .sidebar.closed {
            margin-right: 0;
          }
        }
      ` }} />
    </div>
  );
};

export default ChatLayout;
