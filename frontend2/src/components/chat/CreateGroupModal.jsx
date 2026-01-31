import React, { useState, useEffect } from 'react';
import { X, Check, Loader2, Sparkles, Users } from 'lucide-react';
import apiClient from '../../api/client';

const CreateGroupModal = ({ isOpen, onClose, onSuccess }) => {
    const [agents, setAgents] = useState([]);
    const [selectedAgents, setSelectedAgents] = useState([]);
    const [title, setTitle] = useState('');
    const [loading, setLoading] = useState(false);
    const [fetching, setFetching] = useState(false);

    useEffect(() => {
        if (isOpen) {
            fetchMyAgents();
        }
    }, [isOpen]);

    const fetchMyAgents = async () => {
        setFetching(true);
        try {
            const res = await apiClient.get('/agents/my');
            setAgents(res.data);
        } catch (err) {
            console.error("Failed to fetch my agents", err);
        } finally {
            setFetching(false);
        }
    };

    const toggleAgent = (id) => {
        if (selectedAgents.includes(id)) {
            setSelectedAgents(selectedAgents.filter(aid => aid !== id));
        } else {
            setSelectedAgents([...selectedAgents, id]);
        }
    };

    const handleCreate = async (e) => {
        e.preventDefault();
        if (!title.trim() || selectedAgents.length === 0) return;

        setLoading(true);
        try {
            const res = await apiClient.post('/chats/group', {
                title: title.trim(),
                agent_ids: selectedAgents
            });
            onSuccess(res.data);
            onClose();
        } catch (err) {
            console.error("Failed to create group", err);
        } finally {
            setLoading(false);
        }
    };

    if (!isOpen) return null;

    return (
        <div className="modal-overlay">
            <div className="modal-content glass animate-scale-in">
                <header className="modal-header">
                    <div className="modal-title">
                        <div className="title-icon"><Users size={20} /></div>
                        <div>
                            <h3>Create Support Group</h3>
                            <p>Select AI companions to join your group</p>
                        </div>
                    </div>
                    <button className="icon-btn" onClick={onClose}><X size={20} /></button>
                </header>

                <form onSubmit={handleCreate}>
                    <div className="form-group">
                        <label>Group Name</label>
                        <input
                            type="text"
                            placeholder="e.g. My Support Circle"
                            value={title}
                            onChange={(e) => setTitle(e.target.value)}
                            required
                        />
                    </div>

                    <div className="agent-selection">
                        <label>Select Participants ({selectedAgents.length})</label>
                        <div className="agent-grid premium-scroll">
                            {fetching ? (
                                <div className="f-loading"><Loader2 className="animate-spin" /> Fetching agents...</div>
                            ) : agents.length === 0 ? (
                                <div className="f-empty">You don't have any personal agents yet.</div>
                            ) : (
                                agents.map(agent => (
                                    <div
                                        key={agent.id}
                                        className={`agent-card ${selectedAgents.includes(agent.id) ? 'selected' : ''}`}
                                        onClick={() => toggleAgent(agent.id)}
                                    >
                                        <div className="a-avatar">{agent.name[0]}</div>
                                        <div className="a-info">
                                            <span className="a-name">{agent.name}</span>
                                            <span className="a-desc">{agent.description || agent.gender}</span>
                                        </div>
                                        {selectedAgents.includes(agent.id) && (
                                            <div className="a-check"><Check size={14} /></div>
                                        )}
                                    </div>
                                ))
                            )}
                        </div>
                    </div>

                    <div className="modal-footer">
                        <button type="button" className="secondary-btn" onClick={onClose}>Cancel</button>
                        <button
                            type="submit"
                            className="primary-btn"
                            disabled={loading || !title.trim() || selectedAgents.length === 0}
                        >
                            {loading ? <Loader2 size={18} className="animate-spin" /> : 'Create Group'}
                        </button>
                    </div>
                </form>
            </div>

            <style dangerouslySetInnerHTML={{
                __html: `
        .modal-overlay {
          position: fixed;
          top: 0;
          left: 0;
          right: 0;
          bottom: 0;
          background: rgba(0, 0, 0, 0.7);
          backdrop-filter: blur(8px);
          display: flex;
          align-items: center;
          justify-content: center;
          z-index: 1000;
          padding: 20px;
        }

        .modal-content {
          width: 100%;
          max-width: 500px;
          background: var(--bg-card);
          border: 1px solid var(--border);
          border-radius: 24px;
          padding: 32px;
        }

        .modal-header {
          display: flex;
          justify-content: space-between;
          align-items: flex-start;
          margin-bottom: 24px;
        }

        .modal-title {
          display: flex;
          gap: 16px;
        }

        .title-icon {
          width: 44px;
          height: 44px;
          background: var(--primary-glow);
          color: var(--primary);
          border-radius: 12px;
          display: flex;
          align-items: center;
          justify-content: center;
        }

        .modal-title h3 {
          font-size: 20px;
          font-weight: 700;
          margin-bottom: 4px;
        }

        .modal-title p {
          font-size: 14px;
          color: var(--text-dim);
        }

        .form-group {
          margin-bottom: 20px;
        }

        .form-group label {
          display: block;
          font-size: 13px;
          font-weight: 600;
          color: var(--text-muted);
          margin-bottom: 8px;
        }

        .form-group input {
          width: 100%;
          height: 48px;
          background: rgba(255, 255, 255, 0.03);
          border: 1px solid var(--border);
          border-radius: 12px;
          padding: 0 16px;
          color: white;
        }

        .agent-selection label {
          display: block;
          font-size: 13px;
          font-weight: 600;
          color: var(--text-muted);
          margin-bottom: 12px;
        }

        .agent-grid {
          max-height: 240px;
          overflow-y: auto;
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 12px;
          padding-right: 8px;
        }

        .agent-card {
          display: flex;
          align-items: center;
          gap: 10px;
          padding: 10px;
          background: rgba(255, 255, 255, 0.02);
          border: 1px solid var(--border);
          border-radius: 14px;
          cursor: pointer;
          transition: var(--transition);
          position: relative;
        }

        .agent-card:hover {
          background: rgba(255, 255, 255, 0.05);
          border-color: var(--text-dim);
        }

        .agent-card.selected {
          background: rgba(99, 102, 241, 0.1);
          border-color: var(--primary);
        }

        .a-avatar {
          width: 36px;
          height: 36px;
          border-radius: 10px;
          background: var(--bg-accent);
          display: flex;
          align-items: center;
          justify-content: center;
          font-weight: 700;
          font-size: 14px;
        }

        .a-info {
          display: flex;
          flex-direction: column;
          min-width: 0;
        }

        .a-name {
          font-size: 14px;
          font-weight: 600;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }

        .a-desc {
          font-size: 11px;
          color: var(--text-dim);
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }

        .a-check {
          position: absolute;
          top: -6px;
          right: -6px;
          width: 20px;
          height: 20px;
          background: var(--primary);
          color: white;
          border-radius: 50%;
          display: flex;
          align-items: center;
          justify-content: center;
          box-shadow: 0 2px 8px var(--primary-glow);
        }

        .modal-footer {
          margin-top: 32px;
          display: flex;
          justify-content: flex-end;
          gap: 12px;
        }

        .secondary-btn {
          padding: 12px 24px;
          border-radius: 12px;
          font-weight: 600;
          color: var(--text-muted);
        }

        .primary-btn {
          padding: 12px 32px;
          background: var(--primary);
          color: white;
          border-radius: 12px;
          font-weight: 600;
          box-shadow: 0 4px 12px var(--primary-glow);
        }

        .primary-btn:disabled {
          opacity: 0.5;
          cursor: not-allowed;
        }

        .f-loading, .f-empty {
          grid-column: span 2;
          padding: 40px;
          text-align: center;
          color: var(--text-dim);
          font-size: 14px;
        }
      ` }} />
        </div>
    );
};

export default CreateGroupModal;
