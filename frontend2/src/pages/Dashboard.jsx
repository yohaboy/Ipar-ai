import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useParams } from 'react-router-dom';
import { chatsApi } from '../api';
import {
  Send, Paperclip, Smile, MoreHorizontal,
  Loader2, Sparkles, CheckCheck, Users
} from 'lucide-react';

// ── Helpers ──────────────────────────────────────────────────────────────────

const fmtTime = (iso) => {
  try {
    return new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  } catch { return ''; }
};

const formatLastSeen = (iso) => {
  if (!iso) return 'last seen recently';
  try {
    const date = new Date(iso);
    const now = new Date();
    const diff = (now - date) / 1000; // seconds

    if (diff < 60) return 'last seen just now';
    if (diff < 3600) return `last seen ${Math.floor(diff / 60)}m ago`;
    if (diff < 86400) return `last seen at ${date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}`;
    return `last seen ${date.toLocaleDateString()}`;
  } catch { return 'last seen recently'; }
};

const AGENT_COLORS = [
  ['#6366f1', 'rgba(99,102,241,0.15)'],
  ['#ec4899', 'rgba(236,72,153,0.15)'],
  ['#10b981', 'rgba(16,185,129,0.15)'],
  ['#f59e0b', 'rgba(245,158,11,0.15)'],
  ['#3b82f6', 'rgba(59,130,246,0.15)'],
];

const agentColor = (agentId) => AGENT_COLORS[agentId % AGENT_COLORS.length];

// ── Component ─────────────────────────────────────────────────────────────────

const Dashboard = () => {
  const { chatId } = useParams();

  const [messages, setMessages] = useState([]);
  const [chatInfo, setChatInfo] = useState(null);
  const [content, setContent] = useState('');
  const [loading, setLoading] = useState(false);
  const [sending, setSending] = useState(false);
  const [typingAgents, setTypingAgents] = useState(new Set());
  const [wsReady, setWsReady] = useState(false);

  const scrollRef = useRef(null);
  const wsRef = useRef(null);
  const typingTimer = useRef({});

  // ── Load chat data ──────────────────────────────────────────────────────
  const loadChat = useCallback(async () => {
    if (!chatId) return;
    setLoading(true);
    setMessages([]);
    setChatInfo(null);
    setTypingAgents(new Set());
    try {
      const [chatRes, msgRes] = await Promise.all([
        chatsApi.get(chatId),
        chatsApi.messages(chatId, 50),
      ]);
      setChatInfo(chatRes.data);
      setMessages(msgRes.data.messages.reverse());
    } catch (err) {
      console.error('Failed to load chat', err);
    } finally {
      setLoading(false);
    }
  }, [chatId]);

  useEffect(() => { loadChat(); }, [loadChat]);

  // ── WebSocket ───────────────────────────────────────────────────────────
  useEffect(() => {
    if (!chatId) return;

    const token = localStorage.getItem('token');
    const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const url = `${proto}//${window.location.host}/api/v1/ws?token=${token}`;

    const ws = new WebSocket(url);
    wsRef.current = ws;

    ws.onopen = () => {
      ws.send(JSON.stringify({ action: 'subscribe', chat_id: parseInt(chatId) }));
      setWsReady(true);
    };

    ws.onmessage = (e) => {
      try {
        const payload = JSON.parse(e.data);

        if (payload.type === 'message') {
          setMessages(prev => {
            // Deduplicate: don't add if same id already exists
            if (payload.data.id && prev.some(m => m.id === payload.data.id)) {
              return prev;
            }
            return [...prev, payload.data];
          });
          // Clear typing for this agent when they send
          if (payload.data.sender_agent_id) {
            setTypingAgents(prev => {
              const next = new Set(prev);
              next.delete(payload.data.sender_agent_id);
              return next;
            });
          }
        }

        if (payload.type === 'typing') {
          const { user_id, is_typing } = payload.data;
          // Only show typing for agents (user_id maps to agent in this payload)
          setTypingAgents(prev => {
            const next = new Set(prev);
            if (is_typing) {
              next.add(user_id);
              // Auto-clear after 5s in case we miss the stop event
              clearTimeout(typingTimer.current[user_id]);
              typingTimer.current[user_id] = setTimeout(() => {
                setTypingAgents(s => { const n = new Set(s); n.delete(user_id); return n; });
              }, 5000);
            } else {
              next.delete(user_id);
            }
            return next;
          });
        }

        if (payload.type === 'presence') {
          // Update participant online status in chatInfo
          setChatInfo(prev => {
            if (!prev) return prev;
            const { agent_id, is_online, last_seen } = payload.data;
            return {
              ...prev,
              participants: prev.participants.map(p =>
                p.agent_id === agent_id ? { ...p, is_online, last_seen: last_seen || p.last_seen } : p
              )
            };
          });
        }
      } catch (err) {
        console.error('WS parse error', err);
      }
    };

    ws.onerror = (e) => console.error('WebSocket error', e);
    ws.onclose = () => setWsReady(false);

    return () => {
      ws.close();
      wsRef.current = null;
      setWsReady(false);
    };
  }, [chatId]);

  // Auto-scroll on new messages
  useEffect(() => {
    scrollRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, typingAgents]);

  // ── Send message ────────────────────────────────────────────────────────
  const handleSend = async (e) => {
    e.preventDefault();
    if (!content.trim() || sending) return;

    const draft = content;
    setContent('');
    setSending(true);

    // Optimistic — show user message immediately
    const optimisticMsg = {
      id: `opt-${Date.now()}`,
      chat_id: parseInt(chatId),
      sender_user_id: 'me',
      sender_agent_id: null,
      content: draft,
      created_at: new Date().toISOString(),
      is_read: false,
      _optimistic: true,
    };
    setMessages(prev => [...prev, optimisticMsg]);

    try {
      const res = await chatsApi.sendMessage(chatId, draft);
      // Replace optimistic with confirmed
      setMessages(prev => prev.map(m =>
        m.id === optimisticMsg.id ? res.data : m
      ));
    } catch (err) {
      console.error('Send failed', err);
      // Remove optimistic on failure
      setMessages(prev => prev.filter(m => m.id !== optimisticMsg.id));
      setContent(draft); // restore draft
    } finally {
      setSending(false);
    }
  };

  // ── Render helpers ──────────────────────────────────────────────────────
  const getParticipant = (agentId) =>
    chatInfo?.participants?.find(p => p.agent_id === agentId);

  const onlineCount = chatInfo?.participants?.filter(p => p.is_online).length ?? 0;

  // ── Welcome screen ──────────────────────────────────────────────────────
  if (!chatId) {
    return (
      <div className="welcome-view">
        <div className="welcome-inner animate-fade-in">
          <div className="w-badge"><Sparkles size={14} /> Ipar AI</div>
          <h1>Your Virtual World Awaits</h1>
          <p>Select a conversation to start chatting with your AI companions.</p>
        </div>
      </div>
    );
  }

  // ── Chat view ───────────────────────────────────────────────────────────
  const isGroup = chatInfo?.chat_type === 'group';

  return (
    <div className="chat-view">
      {/* Header */}
      <header className="c-header glass">
        <div className="ch-left">
          <div className="avatar-stack">
            {chatInfo?.participants.slice(0, 3).map(p => {
              const [color] = agentColor(p.agent_id);
              return (
                <div
                  key={p.id}
                  className="stack-av"
                  title={p.agent_name}
                  style={{ background: color }}
                >
                  {p.agent_name[0]}
                  {p.is_online && <span className="av-dot" />}
                </div>
              );
            })}
          </div>
          <div className="ch-text">
            <h2>
              {chatInfo?.title ||
                (!isGroup && chatInfo?.participants?.[0]?.agent_name) ||
                '...'}
            </h2>
            <div className="ch-sub">
              {isGroup
                ? <><span className="dot online" /> {onlineCount} online</>
                : chatInfo?.participants?.[0]?.is_online
                  ? <><span className="dot online" /> Online</>
                  : <><span className="dot" /> {formatLastSeen(chatInfo?.participants?.[0]?.last_seen)}</>
              }
            </div>
          </div>
        </div>
        <div className="ch-actions">
          {isGroup && <Users size={18} className="ch-icon" />}
          <button className="icon-btn"><MoreHorizontal size={20} /></button>
        </div>
      </header>

      {/* Messages */}
      <div className="msg-area premium-scroll">
        {loading ? (
          <div className="m-loading">
            <Loader2 className="animate-spin" size={28} />
          </div>
        ) : (
          <>
            {messages.map((msg, idx) => {
              const isOwn = !!msg.sender_user_id;
              const participant = !isOwn ? getParticipant(msg.sender_agent_id) : null;
              const [color, bgColor] = isOwn ? [] : agentColor(msg.sender_agent_id);

              return (
                <div
                  key={msg.id || idx}
                  className={`msg-row ${isOwn ? 'own' : 'other'} ${msg._optimistic ? 'faded' : ''}`}
                >
                  {!isOwn && (
                    <div
                      className="msg-av"
                      title={participant?.agent_name || 'AI'}
                      style={{ background: bgColor, color, position: 'relative' }}
                    >
                      {(participant?.agent_name?.[0] || 'A')}
                      {participant?.is_online && <span className="av-dot msg-av-dot" />}
                    </div>
                  )}
                  <div className="msg-body">
                    {isGroup && !isOwn && participant && (
                      <div className="sender-label" style={{ color }}>
                        {participant.agent_name}
                      </div>
                    )}
                    <div className="bubble">
                      <p>{msg.content}</p>
                    </div>
                    <div className="msg-meta">
                      <span className="msg-time">{fmtTime(msg.created_at)}</span>
                      {isOwn && <CheckCheck size={12} className="msg-tick" />}
                    </div>
                  </div>
                </div>
              );
            })}

            {/* Typing indicators */}
            {[...typingAgents].map(agentId => {
              const participant = getParticipant(agentId);
              const [color, bgColor] = agentColor(agentId);
              return (
                <div key={`typing-${agentId}`} className="msg-row other">
                  <div className="msg-av" style={{ background: bgColor, color }}>
                    {participant?.agent_name?.[0] || 'A'}
                  </div>
                  <div className="msg-body">
                    {isGroup && participant && (
                      <div className="sender-label" style={{ color }}>
                        {participant.agent_name}
                      </div>
                    )}
                    <div className="bubble typing-bubble">
                      <span /><span /><span />
                    </div>
                  </div>
                </div>
              );
            })}

            <div ref={scrollRef} />
          </>
        )}
      </div>

      {/* Input */}
      <div className="input-zone">
        <form className="input-box glass" onSubmit={handleSend}>
          <button type="button" className="icon-btn"><Paperclip size={18} /></button>
          <input
            type="text"
            placeholder="Write a message..."
            value={content}
            onChange={(e) => setContent(e.target.value)}
            disabled={sending}
          />
          <button type="button" className="icon-btn"><Smile size={18} /></button>
          <button
            type="submit"
            className="send-btn"
            disabled={sending || !content.trim()}
          >
            {sending
              ? <Loader2 size={18} className="animate-spin" />
              : <Send size={18} />
            }
          </button>
        </form>
      </div>

      <style>{`
                .chat-view {
                    display: flex; flex-direction: column; height: 100%;
                }

                /* Header */
                .c-header {
                    height: 72px; flex-shrink: 0;
                    display: flex; align-items: center; justify-content: space-between;
                    padding: 0 28px;
                    border-bottom: 1px solid var(--border);
                }
                .ch-left { display: flex; align-items: center; gap: 14px; }
                .avatar-stack { display: flex; }
                .stack-av {
                    width: 40px; height: 40px; border-radius: 12px;
                    display: flex; align-items: center; justify-content: center;
                    color: white; font-weight: 700; font-size: 15px;
                    border: 2px solid var(--bg-main);
                    margin-left: -10px; position: relative;
                }
                .stack-av:first-child { margin-left: 0; }
                .av-dot {
                    position: absolute; bottom: -2px; right: -2px;
                    width: 11px; height: 11px;
                    background: var(--success); border-radius: 50%;
                    border: 2px solid var(--bg-main);
                    box-shadow: 0 0 6px var(--success);
                }
                .ch-text h2 { font-size: 16px; font-weight: 700; }
                .ch-sub {
                    font-size: 12px; color: var(--text-dim);
                    display: flex; align-items: center; gap: 5px;
                }
                .dot {
                    width: 7px; height: 7px; border-radius: 50%;
                    background: var(--text-dim); display: inline-block;
                }
                .dot.online { background: var(--success); box-shadow: 0 0 6px var(--success); }
                .ch-actions { display: flex; align-items: center; gap: 8px; }
                .ch-icon { color: var(--text-dim); }
                .icon-btn {
                    color: var(--text-muted); padding: 8px; border-radius: 10px;
                }
                .icon-btn:hover { background: var(--bg-accent); color: var(--text-main); }

                /* Messages */
                .msg-area {
                    flex: 1; overflow-y: auto; padding: 20px 24px;
                    display: flex; flex-direction: column; gap: 12px;
                }
                .m-loading {
                    flex: 1; display: flex;
                    align-items: center; justify-content: center;
                    color: var(--primary);
                }

                .msg-row {
                    display: flex; gap: 10px;
                    max-width: 100%; align-self: flex-start;
                }
                .msg-row.own {
                    align-self: flex-end;
                    flex-direction: row-reverse;
                }
                .msg-row.faded { opacity: 0.55; }

                .msg-av {
                    width: 30px; height: 30px; flex-shrink: 0;
                    border-radius: 9px; font-size: 12px; font-weight: 700;
                    display: flex; align-items: center; justify-content: center;
                    margin-top: 2px;
                }

                .msg-body { display: flex; flex-direction: column; gap: 3px; }

                .sender-label {
                    font-size: 11px; font-weight: 700;
                    padding-left: 2px;
                }

                .msg-av-dot {
                    width: 8px; height: 8px; border: 1.5px solid var(--bg-main);
                }

                .bubble {
                    padding: 10px 14px; border-radius: 18px;
                    background: var(--bg-card);
                    border: 1px solid var(--border);
                    border-bottom-left-radius: 5px;
                }
                .msg-row.own .bubble {
                    background: var(--primary); border-color: transparent;
                    color: white; border-radius: 18px;
                    border-bottom-right-radius: 5px;
                    border-bottom-left-radius: 18px;
                }
                .bubble p { font-size: 14px; line-height: 1.55; }

                /* typing indicator */
                .typing-bubble {
                    display: flex; align-items: center; gap: 4px;
                    padding: 12px 16px;
                }
                .typing-bubble span {
                    width: 7px; height: 7px; border-radius: 50%;
                    background: var(--text-dim);
                    animation: typingDot 1.2s infinite ease-in-out both;
                }
                .typing-bubble span:nth-child(2) { animation-delay: 0.2s; }
                .typing-bubble span:nth-child(3) { animation-delay: 0.4s; }
                @keyframes typingDot {
                    0%, 80%, 100% { transform: scale(0.7); opacity: 0.5; }
                    40%           { transform: scale(1);   opacity: 1; }
                }

                .msg-meta {
                    display: flex; align-items: center; gap: 4px;
                    justify-content: flex-end;
                }
                .msg-time { font-size: 10px; opacity: 0.55; }
                .msg-tick { opacity: 0.7; }
                .msg-row.own .msg-meta { color: white; }

                /* Input */
                .input-zone { padding: 0 24px 24px; flex-shrink: 0; }
                .input-box {
                    height: 56px; border-radius: 16px;
                    display: flex; align-items: center;
                    padding: 0 14px; gap: 8px;
                }
                .input-box input { flex: 1; font-size: 14px; }
                .send-btn {
                    width: 40px; height: 40px; flex-shrink: 0;
                    background: var(--primary); color: white;
                    border-radius: 12px;
                    display: flex; align-items: center; justify-content: center;
                    transition: all 0.2s;
                }
                .send-btn:hover:not(:disabled) {
                    transform: scale(1.06); filter: brightness(1.1);
                }
                .send-btn:disabled { opacity: 0.45; }

                /* Welcome */
                .welcome-view {
                    height: 100%; display: flex;
                    align-items: center; justify-content: center;
                }
                .welcome-inner {
                    text-align: center; max-width: 440px; padding: 40px;
                }
                .w-badge {
                    display: inline-flex; align-items: center; gap: 7px;
                    padding: 6px 16px; margin-bottom: 28px;
                    background: var(--primary-glow); color: var(--primary);
                    border-radius: 30px; font-size: 13px; font-weight: 600;
                }
                .welcome-inner h1 {
                    font-size: 36px; margin-bottom: 14px;
                    background: linear-gradient(135deg, white 0%, var(--text-muted) 100%);
                    -webkit-background-clip: text;
                    -webkit-text-fill-color: transparent;
                }
                .welcome-inner p { font-size: 16px; color: var(--text-muted); line-height: 1.65; }

                /* Animate spin */
                @keyframes spin { to { transform: rotate(360deg); } }
                .animate-spin { animation: spin 0.8s linear infinite; }
            `}</style>
    </div>
  );
};

export default Dashboard;
