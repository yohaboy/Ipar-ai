import React, { useState, useEffect } from 'react';
import { X, Check, Loader2, Users, Brain } from 'lucide-react';
import { agentsApi, chatsApi } from '../../api';

const PERSONALITY_COLORS = {
  leader: { bg: 'rgba(99,102,241,0.15)', accent: '#6366f1' },
  emotional: { bg: 'rgba(236,72,153,0.15)', accent: '#ec4899' },
  logical: { bg: 'rgba(16,185,129,0.15)', accent: '#10b981' },
  playful: { bg: 'rgba(245,158,11,0.15)', accent: '#f59e0b' },
};

const PERSONALITY_LABELS = {
  leader: '🧭 Leader',
  emotional: '💙 Empathetic',
  logical: '🧮 Logical',
  playful: '🎉 Playful',
};

const CreateGroupModal = ({ isOpen, onClose, onSuccess }) => {
  const [agents, setAgents] = useState([]);
  const [selected, setSelected] = useState([]);
  const [title, setTitle] = useState('');
  const [loading, setLoading] = useState(false);
  const [fetching, setFetching] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (isOpen) {
      setSelected([]);
      setTitle('');
      setError('');
      fetchAgents();
    }
  }, [isOpen]);

  const fetchAgents = async () => {
    setFetching(true);
    try {
      // Use group agent templates — the seeded personalities
      const res = await agentsApi.list();
      const groupAgents = res.data.filter(a => a.is_group_agent);
      setAgents(groupAgents);
    } catch (err) {
      console.error('Failed to fetch agents', err);
    } finally {
      setFetching(false);
    }
  };

  const toggle = (id) => {
    setSelected(prev =>
      prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id]
    );
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    if (!title.trim() || selected.length === 0) return;
    setLoading(true);
    setError('');
    try {
      const res = await chatsApi.createGroup({ title: title.trim(), agent_ids: selected });
      onSuccess(res.data);
      onClose();
    } catch (err) {
      setError('Failed to create group. Please try again.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="modal-overlay" onClick={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal-box glass animate-fade-in">

        {/* Header */}
        <div className="modal-head">
          <div className="mh-icon"><Users size={20} /></div>
          <div>
            <h3>New Group Chat</h3>
            <p>Pick your AI companions for this group</p>
          </div>
          <button className="close-btn" onClick={onClose}><X size={18} /></button>
        </div>

        <form onSubmit={handleCreate}>
          {/* Group name */}
          <div className="field">
            <label>Group Name</label>
            <input
              type="text"
              placeholder="e.g. My Crew"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              autoFocus
              required
            />
          </div>

          {/* Agent picker */}
          <div className="field">
            <label>
              Select Agents
              {selected.length > 0 && (
                <span className="sel-count">{selected.length} selected</span>
              )}
            </label>

            <div className="agent-list premium-scroll">
              {fetching ? (
                <div className="list-state">
                  <Loader2 className="animate-spin" size={22} />
                  <span>Loading agents...</span>
                </div>
              ) : agents.length === 0 ? (
                <div className="list-state">
                  <Brain size={22} />
                  <span>No agents available</span>
                </div>
              ) : (
                agents.map(agent => {
                  const ptype = agent.personality_archetype || 'leader';
                  const colors = PERSONALITY_COLORS[ptype] || PERSONALITY_COLORS.leader;
                  const isSelected = selected.includes(agent.id);
                  return (
                    <div
                      key={agent.id}
                      className={`agent-row ${isSelected ? 'sel' : ''}`}
                      onClick={() => toggle(agent.id)}
                      style={isSelected ? { borderColor: colors.accent, background: colors.bg } : {}}
                    >
                      <div
                        className="ar-avatar"
                        style={{ background: colors.bg, color: colors.accent }}
                      >
                        {agent.name[0]}
                      </div>
                      <div className="ar-info">
                        <span className="ar-name">{agent.name}</span>
                        <span className="ar-tag" style={{ color: colors.accent }}>
                          {PERSONALITY_LABELS[ptype] || ptype}
                        </span>
                      </div>
                      <div className={`ar-check ${isSelected ? 'vis' : ''}`}
                        style={{ background: colors.accent }}>
                        <Check size={11} />
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>

          {error && <p className="form-error">{error}</p>}

          {/* Footer */}
          <div className="modal-foot">
            <button type="button" className="btn-ghost" onClick={onClose}>Cancel</button>
            <button
              type="submit"
              className="btn-primary"
              disabled={loading || !title.trim() || selected.length === 0}
            >
              {loading
                ? <><Loader2 size={15} className="animate-spin" /> Creating...</>
                : 'Create Group'
              }
            </button>
          </div>
        </form>
      </div>

      <style>{`
                .modal-overlay {
                    position: fixed; inset: 0;
                    background: rgba(0,0,0,0.65);
                    backdrop-filter: blur(10px);
                    display: flex; align-items: center; justify-content: center;
                    z-index: 1000; padding: 20px;
                }
                .modal-box {
                    width: 100%; max-width: 460px;
                    background: var(--bg-card);
                    border: 1px solid var(--border);
                    border-radius: 24px;
                    padding: 28px;
                }
                .modal-head {
                    display: flex; align-items: flex-start; gap: 14px;
                    margin-bottom: 24px;
                }
                .mh-icon {
                    width: 42px; height: 42px; flex-shrink: 0;
                    background: var(--primary-glow); color: var(--primary);
                    border-radius: 12px;
                    display: flex; align-items: center; justify-content: center;
                }
                .modal-head h3 { font-size: 18px; font-weight: 700; margin-bottom: 2px; }
                .modal-head p  { font-size: 13px; color: var(--text-dim); }
                .close-btn {
                    margin-left: auto; color: var(--text-dim);
                    padding: 6px; border-radius: 8px;
                }
                .close-btn:hover { background: var(--bg-accent); color: var(--text-main); }
                .field { margin-bottom: 18px; }
                .field label {
                    display: flex; align-items: center; gap: 8px;
                    font-size: 12px; font-weight: 600;
                    color: var(--text-muted); text-transform: uppercase;
                    letter-spacing: 0.5px; margin-bottom: 10px;
                }
                .sel-count {
                    background: var(--primary-glow); color: var(--primary);
                    font-size: 11px; padding: 2px 8px; border-radius: 20px;
                }
                .field input {
                    width: 100%; height: 46px;
                    background: rgba(255,255,255,0.04);
                    border: 1px solid var(--border);
                    border-radius: 12px; padding: 0 14px;
                    color: var(--text-main); font-size: 14px;
                    transition: border-color 0.2s;
                }
                .field input:focus { border-color: var(--primary); }
                .agent-list {
                    max-height: 220px; overflow-y: auto;
                    display: flex; flex-direction: column; gap: 8px;
                }
                .list-state {
                    display: flex; align-items: center; justify-content: center;
                    gap: 10px; padding: 32px;
                    color: var(--text-dim); font-size: 14px;
                }
                .agent-row {
                    display: flex; align-items: center; gap: 12px;
                    padding: 12px; border-radius: 14px;
                    border: 1px solid var(--border);
                    cursor: pointer; transition: all 0.18s;
                    position: relative;
                }
                .agent-row:hover { border-color: var(--text-dim); background: var(--bg-accent); }
                .ar-avatar {
                    width: 38px; height: 38px; flex-shrink: 0;
                    border-radius: 10px;
                    display: flex; align-items: center; justify-content: center;
                    font-size: 16px; font-weight: 700;
                }
                .ar-info { display: flex; flex-direction: column; flex: 1; min-width: 0; }
                .ar-name { font-size: 14px; font-weight: 600; }
                .ar-tag  { font-size: 11px; font-weight: 500; margin-top: 2px; }
                .ar-check {
                    width: 20px; height: 20px;
                    color: white; border-radius: 50%;
                    display: flex; align-items: center; justify-content: center;
                    opacity: 0; transform: scale(0.6);
                    transition: all 0.15s;
                }
                .ar-check.vis { opacity: 1; transform: scale(1); }
                .form-error {
                    font-size: 13px; color: var(--error);
                    margin-bottom: 12px;
                }
                .modal-foot {
                    margin-top: 24px;
                    display: flex; justify-content: flex-end; gap: 10px;
                }
                .btn-ghost {
                    padding: 10px 20px; border-radius: 10px;
                    font-size: 14px; font-weight: 600; color: var(--text-muted);
                }
                .btn-ghost:hover { background: var(--bg-accent); color: var(--text-main); }
                .btn-primary {
                    padding: 10px 24px;
                    background: var(--primary); color: white;
                    border-radius: 10px; font-size: 14px; font-weight: 600;
                    box-shadow: 0 4px 14px var(--primary-glow);
                    display: flex; align-items: center; gap: 7px;
                    transition: all 0.2s;
                }
                .btn-primary:hover:not(:disabled) {
                    filter: brightness(1.1); transform: translateY(-1px);
                }
                .btn-primary:disabled { opacity: 0.45; cursor: not-allowed; }
                @keyframes scaleIn {
                    from { opacity:0; transform: scale(0.95) translateY(10px); }
                    to   { opacity:1; transform: scale(1) translateY(0); }
                }
            `}</style>
    </div>
  );
};

export default CreateGroupModal;
