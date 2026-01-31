import React, { useState, useEffect, useRef } from 'react';
import { useParams } from 'react-router-dom';
import apiClient from '../api/client';
import {
  Send, Paperclip, Smile, MoreHorizontal, Phone, Video,
  User, CheckCheck, Loader2, Sparkles, AlertCircle
} from 'lucide-react';

const Dashboard = () => {
  const { chatId } = useParams();
  const [messages, setMessages] = useState([]);
  const [chatInfo, setChatInfo] = useState(null);
  const [content, setContent] = useState('');
  const [loading, setLoading] = useState(false);
  const [sending, setSending] = useState(false);
  const [ws, setWs] = useState(null);

  const scrollRef = useRef(null);

  useEffect(() => {
    if (!chatId) return;

    const fetchChatData = async () => {
      setLoading(true);
      try {
        const [chatRes, msgRes] = await Promise.all([
          apiClient.get(`/chats/${chatId}`),
          apiClient.get(`/chats/${chatId}/messages?limit=50`)
        ]);
        setChatInfo(chatRes.data);
        setMessages(msgRes.data.messages.reverse());
      } catch (err) {
        console.error("Failed to load chat", err);
      } finally {
        setLoading(false);
      }
    };

    fetchChatData();
    setupWebSocket();

    return () => {
      if (ws) ws.close();
    };
  }, [chatId]);

  const setupWebSocket = () => {
    const token = localStorage.getItem('token');
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const socket = new WebSocket(`${protocol}//${window.location.host}/api/v1/ws?token=${token}`);

    socket.onopen = () => {
      console.log("WebSocket Connected");
      socket.send(JSON.stringify({ action: 'subscribe', chat_id: parseInt(chatId) }));
    };

    socket.onmessage = (event) => {
      const payload = JSON.parse(event.data);
      console.log("WebSocket Message Received:", payload);
      if (payload.type === 'message') {
        setMessages(prev => [...prev, payload.data]);
        scrollToBottom();
      }
    };

    socket.onerror = (error) => {
      console.error("WebSocket Error:", error);
    };

    socket.onclose = () => {
      console.log("WebSocket Disconnected");
    };

    setWs(socket);
  };

  const scrollToBottom = () => {
    setTimeout(() => {
      scrollRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, 100);
  };

  useEffect(scrollToBottom, [messages]);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!content.trim() || sending) return;

    setSending(true);
    try {
      const res = await apiClient.post(`/chats/${chatId}/messages`, { content });
      // WS will handle adding to list, but we can optimistically update if needed
      setContent('');
    } catch (err) {
      console.error("Failed to send", err);
    } finally {
      setSending(false);
    }
  };

  if (!chatId) {
    return (
      <div className="welcome-view">
        <div className="welcome-content animate-fade-in">
          <div className="sparkle-badge">
            <Sparkles size={16} /> Welcome
          </div>
          <h1>Your Virtual World Awaits</h1>
          <p>Select a conversation to start interacting with your AI companions. They've been waiting for you.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="chat-view">
      {/* Chat Header */}
      <header className="chat-header glass">
        <div className="chat-header-info">
          <div className="avatar-stack">
            {chatInfo?.participants.map(p => (
              <div key={p.id} className="h-avatar" title={p.agent_name}>
                {p.agent_name[0]}
              </div>
            ))}
          </div>
          <div className="h-text">
            <h2>{chatInfo?.title || 'Loading...'}</h2>
            <div className="h-status">
              <span className="status-dot online"></span>
              {chatInfo?.participants.length} Active Participants
            </div>
          </div>
        </div>
        <div className="chat-header-actions">
          <button className="icon-btn"><Phone size={20} /></button>
          <button className="icon-btn"><Video size={20} /></button>
          <div className="divider"></div>
          <button className="icon-btn"><MoreHorizontal size={20} /></button>
        </div>
      </header>

      {/* Messages Area */}
      <div className="messages-container premium-scroll">
        {loading ? (
          <div className="loading-overlay">
            <Loader2 className="animate-spin" size={32} />
          </div>
        ) : (
          messages.map((msg, idx) => {
            const isOwn = msg.sender_user_id;
            const senderAgent = !isOwn ? chatInfo?.participants.find(p => p.agent_id === msg.sender_agent_id) : null;

            return (
              <div key={msg.id || idx} className={`msg-row ${isOwn ? 'own' : 'other'}`}>
                {!isOwn && (
                  <div className="msg-avatar" title={senderAgent?.agent_name || 'AI'}>
                    {senderAgent?.agent_name?.[0] || 'AI'}
                  </div>
                )}
                <div className="msg-bubble">
                  {chatInfo?.chat_type === 'group' && !isOwn && senderAgent && (
                    <div className="sender-name">{senderAgent.agent_name}</div>
                  )}
                  <p>{msg.content}</p>
                  <div className="msg-footer">
                    <span className="msg-time">
                      {new Date(msg.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                    </span>
                    {isOwn && <CheckCheck size={14} className="msg-check" />}
                  </div>
                </div>
              </div>
            );
          })
        )}
        <div ref={scrollRef} />
      </div>

      {/* Input Area */}
      <div className="input-area">
        <form className="input-box glass" onSubmit={handleSend}>
          <button type="button" className="icon-btn"><Paperclip size={20} /></button>
          <input
            type="text"
            placeholder="Write a message..."
            value={content}
            onChange={(e) => setContent(e.target.value)}
          />
          <button type="button" className="icon-btn"><Smile size={20} /></button>
          <button type="submit" className="send-btn" disabled={sending || !content.trim()}>
            {sending ? <Loader2 size={20} className="animate-spin" /> : <Send size={20} />}
          </button>
        </form>
      </div>

      <style dangerouslySetInnerHTML={{
        __html: `
        .chat-view {
          display: flex;
          flex-direction: column;
          height: 100%;
        }

        .chat-header {
          height: 80px;
          display: flex;
          align-items: center;
          justify-content: space-between;
          padding: 0 32px;
          border-bottom: 1px solid var(--border);
          flex-shrink: 0;
        }

        .chat-header-info {
          display: flex;
          align-items: center;
          gap: 16px;
        }

        .avatar-stack {
          display: flex;
        }

        .h-avatar {
          width: 44px;
          height: 44px;
          border-radius: 12px;
          background: linear-gradient(135deg, #6366f1, #a855f7);
          display: flex;
          align-items: center;
          justify-content: center;
          color: white;
          font-weight: 700;
          border: 2px solid var(--bg-main);
          margin-left: -12px;
        }

        .h-avatar:first-child { margin-left: 0; }

        .h-text h2 {
          font-size: 18px;
          font-weight: 700;
        }

        .h-status {
          font-size: 12px;
          color: var(--text-dim);
          display: flex;
          align-items: center;
          gap: 6px;
        }

        .status-dot {
          width: 8px;
          height: 8px;
          border-radius: 50%;
          background: var(--text-dim);
        }

        .status-dot.online {
          background: var(--success);
          box-shadow: 0 0 10px var(--success);
        }

        .chat-header-actions {
          display: flex;
          align-items: center;
          gap: 8px;
        }

        .divider {
          width: 1px;
          height: 24px;
          background: var(--border);
          margin: 0 8px;
        }

        .messages-container {
          flex: 1;
          overflow-y: auto;
          padding: 24px;
          display: flex;
          flex-direction: column;
          gap: 16px;
        }

        .msg-row {
          display: flex;
          gap: 12px;
          max-width: 80%;
        }

        .msg-row.own {
          align-self: flex-end;
          flex-direction: row-reverse;
        }

        .msg-avatar {
          width: 32px;
          height: 32px;
          border-radius: 10px;
          background: var(--bg-accent);
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 10px;
          font-weight: 700;
          color: var(--text-dim);
          flex-shrink: 0;
          margin-top: 4px;
        }

        .msg-bubble {
          padding: 12px 16px;
          border-radius: 18px;
          background: var(--bg-card);
          border: 1px solid var(--border);
          position: relative;
        }

        .msg-row.own .msg-bubble {
          background: var(--primary);
          border-color: transparent;
          color: white;
          border-bottom-right-radius: 4px;
        }

        .msg-row.other .msg-bubble {
          border-bottom-left-radius: 4px;
        }

        .sender-name {
          font-size: 11px;
          font-weight: 700;
          color: var(--primary);
          margin-bottom: 4px;
          opacity: 0.9;
        }

        .msg-bubble p {
          font-size: 15px;
          line-height: 1.5;
        }

        .msg-footer {
          display: flex;
          align-items: center;
          justify-content: flex-end;
          gap: 4px;
          margin-top: 4px;
        }

        .msg-time {
          font-size: 10px;
          opacity: 0.6;
        }

        .msg-check {
          opacity: 0.8;
        }

        .input-area {
          padding: 0 32px 32px;
          flex-shrink: 0;
        }

        .input-box {
          height: 60px;
          border-radius: 18px;
          display: flex;
          align-items: center;
          padding: 0 16px;
          gap: 8px;
        }

        .input-box input {
          flex: 1;
          font-size: 15px;
        }

        .send-btn {
          width: 44px;
          height: 44px;
          background: var(--primary);
          color: white;
          border-radius: 14px;
          display: flex;
          align-items: center;
          justify-content: center;
          transition: var(--transition);
        }

        .send-btn:hover:not(:disabled) {
          transform: scale(1.05);
          filter: brightness(1.1);
        }

        .send-btn:disabled {
          opacity: 0.5;
        }

        .welcome-view {
          height: 100%;
          display: flex;
          align-items: center;
          justify-content: center;
          text-align: center;
          padding: 40px;
        }

        .welcome-content {
          max-width: 480px;
        }

        .sparkle-badge {
          display: inline-flex;
          align-items: center;
          gap: 8px;
          padding: 6px 16px;
          background: var(--primary-glow);
          color: var(--primary);
          border-radius: 30px;
          font-weight: 600;
          font-size: 14px;
          margin-bottom: 24px;
        }

        .welcome-view h1 {
          font-size: 42px;
          margin-bottom: 16px;
          background: linear-gradient(135deg, white 0%, var(--text-muted) 100%);
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
        }

        .welcome-view p {
          font-size: 18px;
          color: var(--text-muted);
          line-height: 1.6;
        }

        .loading-overlay {
          display: flex;
          justify-content: center;
          padding: 50px;
          color: var(--primary);
        }
      ` }} />
    </div>
  );
};

export default Dashboard;
