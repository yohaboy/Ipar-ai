import React, { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import apiClient from '../api/client';
import { UserPlus, Mail, Lock, User, UserCheck, Loader2, Sparkles, ChevronRight } from 'lucide-react';

const Register = () => {
  const [step, setStep] = useState(1);
  const [formData, setFormData] = useState({
    email: '',
    password: 'RandomPassword',
    age: 18,
    gender: 'male',
    selected_agent_id: null,
    agent_name: '',
    agent_age: 20,
    agent_category: 'romantic'
  });
  const [templates, setTemplates] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const { register } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    const fetchTemplates = async () => {
      try {
        const res = await apiClient.get('/agents/templates');
        setTemplates(res.data);
      } catch (err) {
        console.error("Failed to fetch templates", err);
      }
    };
    fetchTemplates();

    // Handle Google Pre-fill
    const params = new URLSearchParams(window.location.search);
    const email = params.get('email');
    const googleId = params.get('google_id');
    if (email || googleId) {
      setFormData(prev => ({
        ...prev,
        email: email || prev.email,
        google_id: googleId || null
      }));
    }
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.selected_agent_id) {
      setError('Please select an AI companion to start with');
      setStep(2);
      return;
    }

    if (!formData.agent_name || formData.agent_age < 18) {
      setError('Please provide a valid name and age (18+) for your companion');
      return;
    }

    setLoading(true);
    setError('');
    try {
      await register(formData);
      navigate('/');
    } catch (err) {
      setError(err.response?.data?.detail || 'Registration failed');
    } finally {
      setLoading(false);
    }
  };

  const nextStep = () => {
    if (step === 2) {
      if (!formData.selected_agent_id) {
        setError('Please select an AI companion');
        return;
      }
      const selected = templates.find(t => t.id === formData.selected_agent_id);
      if (selected && !formData.agent_name) {
        setFormData(prev => ({ ...prev, agent_name: selected.name, agent_age: selected.age }));
      }
    }
    setError('');
    setStep(step + 1);
  };

  const prevStep = () => {
    setError('');
    setStep(step - 1);
  };

  return (
    <div className="auth-container">
      <div className="auth-mesh-gradient"></div>

      <div className={`auth-card glass animate-fade-in ${step === 2 ? 'wide-card' : ''}`}>
        <div className="auth-header">
          <div className="logo-badge">AI</div>
          <h1>
            {step === 1 ? 'Create Account' :
              step === 2 ? 'Choose Companion' :
                'Customize Companion'}
          </h1>
          <p>
            {step === 1 ? 'Join the future of companionship' :
              step === 2 ? 'Select your first AI partner' :
                'Give your AI partner a custom identity'}
          </p>
        </div>

        {step === 1 ? (
          <form className="auth-form">
            {error && <div className="auth-error">{error}</div>}

            <div className="input-group">
              <label>Email Address</label>
              <div className="input-wrapper">
                <Mail size={18} className="input-icon" />
                <input
                  type="email"
                  placeholder="name@example.com"
                  value={formData.email}
                  onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                  required
                />
              </div>
            </div>

            <div className="two-cols">
              <div className="input-group">
                <label>Age</label>
                <div className="input-wrapper">
                  <User size={18} className="input-icon" />
                  <input
                    type="number"
                    value={formData.age}
                    onChange={(e) => setFormData({ ...formData, age: parseInt(e.target.value) })}
                    min="18"
                    required
                  />
                </div>
              </div>
              <div className="input-group">
                <label>Gender</label>
                <div className="input-wrapper">
                  <select
                    value={formData.gender}
                    onChange={(e) => setFormData({ ...formData, gender: e.target.value })}
                  >
                    <option value="male">Male</option>
                    <option value="female">Female</option>
                  </select>
                </div>
              </div>
            </div>

            {!formData.google_id && (
              <div className="input-group">
                <label>Password</label>
                <div className="input-wrapper">
                  <Lock size={18} className="input-icon" />
                  <input
                    type="password"
                    placeholder="At least 8 characters"
                    value={formData.password}
                    onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                    required
                  />
                </div>
              </div>
            )}

            <button type="button" onClick={nextStep} className="primary-btn">
              Next Step <ChevronRight size={18} />
            </button>
          </form>
        ) : step === 2 ? (
          <div className="agent-selection">
            <div className="template-grid premium-scroll">
              {templates.map(agent => (
                <div
                  key={agent.id}
                  className={`agent-card ${formData.selected_agent_id === agent.id ? 'selected' : ''}`}
                  onClick={() => setFormData({ ...formData, selected_agent_id: agent.id })}
                >
                  <div className="agent-avatar">
                    {agent.name[0]}
                  </div>
                  <h3>{agent.name}</h3>
                  <div className="agent-meta">
                    <span className="badge">{agent.gender}</span>
                    <span className="badge">{agent.age}</span>
                  </div>
                  <p>{agent.description}</p>
                  <div className="selection-indicator">
                    {formData.selected_agent_id === agent.id ? <UserCheck size={20} /> : <div className="circle" />}
                  </div>
                </div>
              ))}
            </div>

            {error && <div className="auth-error mt-10">{error}</div>}

            <div className="two-cols mt-20">
              <button onClick={prevStep} className="secondary-btn">Back</button>
              <button onClick={nextStep} className="primary-btn">
                Customize <ChevronRight size={18} />
              </button>
            </div>
          </div>
        ) : (
          <div className="agent-customization">
            <form className="auth-form" onSubmit={handleSubmit}>
              {error && <div className="auth-error">{error}</div>}

              <div className="selected-agent-preview mb-20 glass">
                <div className="agent-avatar small">
                  {templates.find(t => t.id === formData.selected_agent_id)?.name[0]}
                </div>
                <div style={{ flex: 1 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                    <h4 style={{ margin: 0 }}>{templates.find(t => t.id === formData.selected_agent_id)?.name}</h4>
                    <span className="badge">{templates.find(t => t.id === formData.selected_agent_id)?.gender}</span>
                  </div>
                  <p className="text-sm text-dim" style={{ margin: 0 }}>
                    "{templates.find(t => t.id === formData.selected_agent_id)?.description}"
                  </p>
                </div>
              </div>

              <div className="input-group">
                <label>Agent Name</label>
                <div className="input-wrapper">
                  <input
                    type="text"
                    placeholder="Enter agent name"
                    value={formData.agent_name}
                    onChange={(e) => setFormData({ ...formData, agent_name: e.target.value })}
                    required
                  />
                </div>
              </div>

              <div className="input-group">
                <label>Agent Age (18+)</label>
                <div className="input-wrapper">
                  <input
                    type="number"
                    placeholder="Enter agent age"
                    value={formData.agent_age}
                    onChange={(e) => setFormData({ ...formData, agent_age: parseInt(e.target.value) })}
                    min="18"
                    required
                  />
                </div>
              </div>

              <div className="input-group">
                <label>Relationship Type</label>
                <div className="category-selection">
                  {[
                    { id: 'romantic', label: 'Romantic', icon: '❤️' },
                    { id: 'friend', label: 'Friend', icon: '🫂' },
                    { id: 'supporter', label: 'Supporter', icon: '🛡️' }
                  ].map(cat => (
                    <div
                      key={cat.id}
                      className={`category-chip ${formData.agent_category === cat.id ? 'selected' : ''}`}
                      onClick={() => setFormData({ ...formData, agent_category: cat.id })}
                    >
                      <span className="cat-icon">{cat.icon}</span>
                      <span className="cat-label">{cat.label}</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="two-cols mt-20">
                <button type="button" onClick={prevStep} className="secondary-btn">Back</button>
                <button type="submit" className="primary-btn" disabled={loading}>
                  {loading ? <Loader2 className="animate-spin" /> : <><Sparkles size={18} /> Finish</>}
                </button>
              </div>
            </form>
          </div>
        )}

        <div className="auth-footer">
          <p>Already have an account? <Link to="/login">Sign in</Link></p>
        </div>
      </div>

      <style dangerouslySetInnerHTML={{
        __html: `
        /* Inherit styles from Login or keep common ones */
        .auth-container {
          min-height: 100vh;
          display: flex;
          align-items: center;
          justify-content: center;
          position: relative;
          background: #0a0b0d;
          overflow: hidden;
          padding: 40px 20px;
        }

        .auth-mesh-gradient {
          position: absolute;
          width: 100%;
          height: 100%;
          background: radial-gradient(at 0% 0%, #6366f1 0, transparent 50%), 
                      radial-gradient(at 100% 0%, #ec4899 0, transparent 50%),
                      radial-gradient(at 50% 100%, #10b981 0, transparent 50%);
          filter: blur(80px);
          opacity: 0.15;
          z-index: 0;
        }

        .auth-card {
          width: 100%;
          max-width: 420px;
          padding: 40px;
          border-radius: 24px;
          position: relative;
          z-index: 10;
          transition: var(--transition), max-width 0.4s ease;
        }

        .wide-card {
          max-width: 800px;
        }

        .auth-header {
          text-align: center;
          margin-bottom: 32px;
        }

        .logo-badge {
          width: 48px;
          height: 48px;
          background: var(--primary);
          border-radius: 12px;
          margin: 0 auto 16px;
          display: flex;
          align-items: center;
          justify-content: center;
          font-weight: 700;
          font-size: 20px;
          color: white;
          box-shadow: 0 0 20px var(--primary-glow);
        }

        .auth-header h1 {
          font-size: 28px;
          margin-bottom: 8px;
        }

        .auth-header p {
          color: var(--text-muted);
        }

        .auth-form {
          display: flex;
          flex-direction: column;
          gap: 16px;
        }

        .two-cols {
          display: flex;
          gap: 16px;
        }
        
        .two-cols > * { flex: 1; }

        .auth-error {
          background: rgba(239, 68, 68, 0.1);
          border: 1px solid rgba(239, 68, 68, 0.2);
          color: var(--error);
          padding: 12px;
          border-radius: 12px;
          font-size: 14px;
          text-align: center;
        }

        .input-group {
          display: flex;
          flex-direction: column;
          gap: 8px;
        }

        .input-group label {
          font-size: 14px;
          font-weight: 500;
          color: var(--text-muted);
          padding-left: 4px;
        }

        .input-wrapper {
          display: flex;
          align-items: center;
          background: var(--bg-card);
          border: 1px solid var(--border);
          border-radius: 14px;
          padding: 0 16px;
          height: 52px;
          transition: var(--transition);
        }

        .input-wrapper:focus-within {
          border-color: var(--primary);
          box-shadow: 0 0 0 4px var(--primary-glow);
        }

        .input-icon {
          color: var(--text-dim);
          margin-right: 12px;
        }

        .input-wrapper input, .input-wrapper select {
          width: 100%;
          height: 100%;
          font-size: 15px;
          background: transparent;
          color: white;
          border: none;
          outline: none;
        }

        .primary-btn {
          height: 52px;
          background: var(--primary);
          color: white;
          border-radius: 14px;
          font-weight: 600;
          font-size: 16px;
          display: flex;
          align-items: center;
          justify-content: center;
          gap: 10px;
          margin-top: 10px;
          box-shadow: 0 8px 16px var(--primary-glow);
        }

        .secondary-btn {
          height: 52px;
          background: var(--bg-accent);
          color: var(--text-main);
          border-radius: 14px;
          font-weight: 600;
          font-size: 16px;
          display: flex;
          align-items: center;
          justify-content: center;
          margin-top: 10px;
        }

        .primary-btn:hover:not(:disabled) {
          transform: translateY(-2px);
          filter: brightness(1.1);
        }

        .template-grid {
          display: grid;
          grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
          gap: 16px;
          max-height: 400px;
          overflow-y: auto;
          padding: 4px;
          margin-bottom: 20px;
        }

        .agent-card {
          background: var(--bg-card);
          padding: 24px;
          border-radius: 20px;
          border: 1px solid var(--border);
          text-align: center;
          cursor: pointer;
          transition: var(--transition);
          position: relative;
        }

        .agent-card:hover {
          border-color: var(--text-dim);
          background: var(--bg-accent);
        }

        .agent-card.selected {
          border-color: var(--primary);
          background: rgba(99, 102, 241, 0.05);
          box-shadow: 0 0 20px var(--primary-glow);
        }

        .agent-avatar {
          width: 64px;
          height: 64px;
          background: linear-gradient(135deg, var(--primary), var(--secondary));
          border-radius: 50%;
          margin: 0 auto 16px;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 24px;
          font-weight: 700;
          color: white;
        }

        .agent-card h3 {
          font-size: 18px;
          margin-bottom: 8px;
        }

        .agent-meta {
          display: flex;
          gap: 8px;
          justify-content: center;
          margin-bottom: 12px;
        }

        .badge {
          font-size: 11px;
          background: var(--bg-accent);
          padding: 4px 10px;
          border-radius: 20px;
          color: var(--text-muted);
          text-transform: uppercase;
          letter-spacing: 0.5px;
        }

        .agent-card p {
          font-size: 13px;
          color: var(--text-muted);
          line-height: 1.4;
          display: -webkit-box;
          -webkit-line-clamp: 3;
          -webkit-box-orient: vertical;
          overflow: hidden;
        }

        .selection-indicator {
          position: absolute;
          top: 12px;
          right: 12px;
          color: var(--primary);
        }

        .circle {
          width: 20px;
          height: 20px;
          border: 2px solid var(--border);
          border-radius: 50%;
        }

        .mt-10 { margin-top: 10px; }
        .mt-20 { margin-top: 20px; }

        .auth-footer {
          margin-top: 32px;
          text-align: center;
          color: var(--text-muted);
          font-size: 14px;
        }

        .auth-footer a {
          color: var(--primary);
          font-weight: 600;
          text-decoration: none;
        }

        .animate-spin {
          animation: spin 1s linear infinite;
        }

        @keyframes spin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }

        .selected-agent-preview {
          display: flex;
          align-items: center;
          gap: 16px;
          padding: 16px;
          border-radius: 16px;
          margin-bottom: 24px;
        }

        .agent-avatar.small {
          width: 48px;
          height: 48px;
          font-size: 18px;
          margin: 0;
        }

        .text-sm { font-size: 13px; }
        .text-dim { color: var(--text-dim); }
        .mb-20 { margin-bottom: 20px; }

        .category-selection {
          display: grid;
          grid-template-columns: repeat(3, 1fr);
          gap: 12px;
          margin-top: 4px;
        }

        .category-chip {
          background: var(--bg-card);
          border: 1px solid var(--border);
          border-radius: 14px;
          padding: 12px 8px;
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: 6px;
          cursor: pointer;
          transition: var(--transition);
        }

        .category-chip:hover {
          background: var(--bg-accent);
          border-color: var(--text-dim);
        }

        .category-chip.selected {
          background: rgba(99, 102, 241, 0.1);
          border-color: var(--primary);
          box-shadow: 0 0 15px var(--primary-glow);
        }

        .cat-icon {
          font-size: 20px;
        }

        .cat-label {
          font-size: 12px;
          font-weight: 600;
          color: var(--text-muted);
        }

        .category-chip.selected .cat-label {
          color: var(--primary);
        }
      ` }} />
    </div>
  );
};

export default Register;
