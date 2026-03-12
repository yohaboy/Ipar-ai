import React, { useState, useEffect, useCallback } from 'react';
import { Outlet, useNavigate, useParams, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { chatsApi } from '../api';
import {
  MessageSquare, Users, LogOut, Search, Plus,
  Menu, X, ShieldCheck, User as UserIcon
} from 'lucide-react';
import CreateGroupModal from '../components/chat/CreateGroupModal';

const getAvatarLetter = (chat) => {
  const t = chat.title || '';
  // "Chat with Alex" -> "A"
  const withName = t.split('with ')[1];
  return withName ? withName[0] : t[0] || '?';
};

const formatTime = (iso) => {
  try {
    return new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  } catch { return ''; }
};

const ChatLayout = () => {
  const [chats, setChats] = useState([]);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const { user, logout } = useAuth();
  const { chatId } = useParams();
  const navigate = useNavigate();

  const fetchChats = useCallback(async () => {
    try {
      const res = await chatsApi.list();
      setChats(res.data);
    } catch (err) {
      console.error('Failed to fetch chats', err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchChats(); }, [fetchChats]);

  // Re-fetch when navigating to a new chat (to update last_message_at order)
  useEffect(() => { fetchChats(); }, [chatId]);

  const handleCreateSuccess = (newChat) => {
    fetchChats();
    navigate(`/chat/${newChat.id}`);
  };

  // Filter chats by search
  const filtered = chats.filter(c =>
    (c.title || '').toLowerCase().includes(search.toLowerCase())
  );
  const personal = filtered.filter(c => c.chat_type === 'personal');
  const groups = filtered.filter(c => c.chat_type === 'group');

  const userName = user?.email?.split('@')[0] || 'You';

  return (
    <div className="layout-root">
      {/* ── Sidebar ───────────────────────────────────────── */}
      <aside className={`sidebar glass ${sidebarOpen ? 'open' : 'closed'}`}>
        {/* Header */}
        <div className="sb-header">
          <div className="sb-logo">
            <div className="sb-logo-icon">AI</div>
            <span>Companion</span>
          </div>
          <button className="icon-btn" onClick={() => setSidebarOpen(false)} title="Collapse">
            <X size={18} />
          </button>
        </div>

        {/* Search + New */}
        <div className="sb-search-row">
          <div className="search-bar">
            <Search size={15} />
            <input
              type="text"
              placeholder="Search chats..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <button
            className="new-btn"
            onClick={() => setShowModal(true)}
            title="New Group Chat"
          >
            <Plus size={18} />
          </button>
        </div>

        {/* Chat list */}
        <nav className="sb-list premium-scroll">
          {/* Direct Messages */}
          {personal.length > 0 && (
            <>
              <div className="section-label">Direct Messages</div>
              {personal.map(chat => (
                <Link
                  key={chat.id}
                  to={`/chat/${chat.id}`}
                  className={`chat-item ${chatId === String(chat.id) ? 'active' : ''}`}
                >
                  <div className="ci-avatar personal">
                    {getAvatarLetter(chat)}
                    {chat.is_online && <div className="av-dot" />}
                  </div>
                  <div className="ci-info">
                    <div className="ci-top">
                      <span className="ci-name">
                        {chat.title?.split('Chat with ')[1] || chat.title}
                      </span>
                      <span className="ci-time">{formatTime(chat.last_message_at)}</span>
                    </div>
                    <p className="ci-preview">Personal chat</p>
                  </div>
                </Link>
              ))}
            </>
          )}

          {/* Group Chats */}
          {groups.length > 0 && (
            <>
              <div className="section-label" style={{ marginTop: 20 }}>Group Chats</div>
              {groups.map(chat => (
                <Link
                  key={chat.id}
                  to={`/chat/${chat.id}`}
                  className={`chat-item ${chatId === String(chat.id) ? 'active' : ''}`}
                >
                  <div className="ci-avatar group">
                    <Users size={16} />
                  </div>
                  <div className="ci-info">
                    <div className="ci-top">
                      <span className="ci-name">{chat.title}</span>
                      <span className="ci-time">{formatTime(chat.last_message_at)}</span>
                    </div>
                    <p className="ci-preview">Group conversation</p>
                  </div>
                </Link>
              ))}
            </>
          )}

          {!loading && filtered.length === 0 && (
            <div className="sb-empty">
              {search ? 'No chats match your search.' : (
                <>
                  <p>No chats yet.</p>
                  <button className="start-btn" onClick={() => setShowModal(true)}>
                    <Plus size={14} /> New Group Chat
                  </button>
                </>
              )}
            </div>
          )}
        </nav>

        {/* User footer */}
        <div className="sb-footer">
          <div className="user-card">
            <div className="uc-avatar"><UserIcon size={18} /></div>
            <div className="uc-info">
              <span className="uc-name">{userName}</span>
              <span className="uc-status">
                <ShieldCheck size={11} /> Verified
              </span>
            </div>
            <button className="logout-btn" onClick={logout} title="Sign out">
              <LogOut size={16} />
            </button>
          </div>
        </div>
      </aside>

      {/* ── Main ──────────────────────────────────────────── */}
      <main className="main-pane">
        {!sidebarOpen && (
          <button className="menu-fab glass" onClick={() => setSidebarOpen(true)} title="Open sidebar">
            <Menu size={20} />
          </button>
        )}
        <Outlet />
      </main>

      {/* Modal */}
      <CreateGroupModal
        isOpen={showModal}
        onClose={() => setShowModal(false)}
        onSuccess={handleCreateSuccess}
      />

      <style>{`
                .layout-root {
                    display: flex; height: 100vh; width: 100vw;
                    background: var(--bg-main); overflow: hidden;
                }

                /* ── Sidebar ── */
                .sidebar {
                    width: 300px; flex-shrink: 0;
                    display: flex; flex-direction: column;
                    height: 100%;
                    border-right: 1px solid var(--border);
                    transition: transform 0.28s cubic-bezier(0.4,0,0.2,1), margin 0.28s;
                    z-index: 100;
                }
                .sidebar.closed {
                    transform: translateX(-100%);
                    margin-right: -300px;
                }

                .sb-header {
                    padding: 22px 20px 14px;
                    display: flex; align-items: center; justify-content: space-between;
                }
                .sb-logo {
                    display: flex; align-items: center; gap: 10px;
                    font-family: 'Outfit', sans-serif;
                    font-weight: 700; font-size: 17px; letter-spacing: -0.4px;
                }
                .sb-logo-icon {
                    width: 30px; height: 30px;
                    background: var(--primary); border-radius: 8px;
                    display: flex; align-items: center; justify-content: center;
                    color: white; font-size: 12px; font-weight: 800;
                }

                .sb-search-row {
                    padding: 0 14px 16px;
                    display: flex; gap: 8px;
                }
                .search-bar {
                    flex: 1; height: 40px;
                    background: var(--bg-card);
                    border: 1px solid var(--border);
                    border-radius: 10px;
                    display: flex; align-items: center;
                    padding: 0 10px; gap: 8px;
                    color: var(--text-dim);
                }
                .search-bar input {
                    flex: 1; font-size: 13px;
                }

                .new-btn {
                    width: 40px; height: 40px; flex-shrink: 0;
                    background: var(--primary); color: white;
                    border-radius: 10px;
                    display: flex; align-items: center; justify-content: center;
                    box-shadow: 0 4px 12px var(--primary-glow);
                    transition: all 0.2s;
                }
                .new-btn:hover { filter: brightness(1.1); transform: scale(1.04); }

                .sb-list {
                    flex: 1; overflow-y: auto;
                    padding: 0 10px;
                }
                .section-label {
                    padding: 16px 10px 8px;
                    font-size: 10px;
                    text-transform: uppercase; letter-spacing: 1.2px;
                    color: var(--text-dim); font-weight: 700;
                }

                .chat-item {
                    display: flex; align-items: center; gap: 11px;
                    padding: 10px; border-radius: 14px;
                    text-decoration: none; color: inherit;
                    margin-bottom: 2px; transition: all 0.18s;
                }
                .chat-item:hover { background: var(--bg-accent); }
                .chat-item.active {
                    background: rgba(99,102,241,0.08);
                    border: 1px solid rgba(99,102,241,0.16);
                }

                .ci-avatar {
                    width: 44px; height: 44px; flex-shrink: 0;
                    border-radius: 14px;
                    display: flex; align-items: center; justify-content: center;
                    font-weight: 700; font-size: 17px; color: white;
                    position: relative;
                }
                .av-dot {
                    position: absolute; bottom: -2px; right: -2px;
                    width: 12px; height: 12px;
                    background: var(--success); border-radius: 50%;
                    border: 2px solid var(--bg-main);
                    box-shadow: 0 0 6px var(--success);
                }
                .ci-avatar.personal { background: linear-gradient(135deg, #6366f1, #a855f7); }
                .ci-avatar.group    { background: linear-gradient(135deg, #f59e0b, #ef4444); }

                .ci-info { flex: 1; min-width: 0; }
                .ci-top {
                    display: flex; justify-content: space-between;
                    align-items: center; margin-bottom: 3px;
                }
                .ci-name {
                    font-weight: 600; font-size: 14px;
                    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
                }
                .ci-time { font-size: 10px; color: var(--text-dim); flex-shrink: 0; }
                .ci-preview {
                    font-size: 12px; color: var(--text-muted);
                    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
                }

                .sb-empty {
                    padding: 48px 20px; text-align: center;
                    color: var(--text-dim); font-size: 13px;
                    display: flex; flex-direction: column; align-items: center; gap: 14px;
                }
                .start-btn {
                    display: flex; align-items: center; gap: 6px;
                    padding: 8px 16px; background: var(--primary-glow);
                    color: var(--primary); border-radius: 8px;
                    font-size: 13px; font-weight: 600;
                }

                .sb-footer {
                    padding: 14px;
                    border-top: 1px solid var(--border);
                }
                .user-card {
                    display: flex; align-items: center; gap: 10px;
                    padding: 10px; background: var(--bg-card);
                    border-radius: 14px; border: 1px solid var(--border);
                }
                .uc-avatar {
                    width: 36px; height: 36px;
                    background: var(--bg-accent); border-radius: 10px;
                    display: flex; align-items: center; justify-content: center;
                    color: var(--text-muted);
                }
                .uc-info {
                    flex: 1; display: flex; flex-direction: column;
                }
                .uc-name { font-size: 13px; font-weight: 600; }
                .uc-status {
                    font-size: 11px; color: var(--success);
                    display: flex; align-items: center; gap: 3px;
                }
                .logout-btn { color: var(--text-dim); padding: 4px; border-radius: 6px; }
                .logout-btn:hover { color: var(--error); }

                /* ── Main ── */
                .main-pane {
                    flex: 1; height: 100%; position: relative;
                    background: #0d0f13; overflow: hidden;
                }
                .menu-fab {
                    position: absolute; top: 20px; left: 20px; z-index: 50;
                    width: 44px; height: 44px; border-radius: 12px;
                    display: flex; align-items: center; justify-content: center;
                    color: var(--text-main);
                    box-shadow: var(--shadow-md);
                }

                .icon-btn {
                    color: var(--text-muted); padding: 7px; border-radius: 9px;
                }
                .icon-btn:hover { background: var(--bg-accent); color: var(--text-main); }

                @media (max-width: 768px) {
                    .sidebar { position: absolute; box-shadow: var(--shadow-lg); }
                    .sidebar.closed { margin-right: 0; }
                }
            `}</style>
    </div>
  );
};

export default ChatLayout;
