import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { LogIn, Mail, Lock, Loader2 } from 'lucide-react';

const Login = () => {
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');
    const { login } = useAuth();
    const navigate = useNavigate();

    const handleSubmit = async (e) => {
        e.preventDefault();
        setLoading(true);
        setError('');
        try {
            await login(email, password);
            navigate('/');
        } catch (err) {
            setError(err.response?.data?.detail || 'Login failed');
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="auth-container">
            <div className="auth-mesh-gradient"></div>

            <div className="auth-card glass animate-fade-in">
                <div className="auth-header">
                    <div className="logo-badge">AI</div>
                    <h1>Welcome Back</h1>
                    <p>Reconnect with your AI companions</p>
                </div>

                <form onSubmit={handleSubmit} className="auth-form">
                    {error && <div className="auth-error">{error}</div>}

                    <div className="input-group">
                        <label>Email Address</label>
                        <div className="input-wrapper">
                            <Mail size={18} className="input-icon" />
                            <input
                                type="email"
                                placeholder="name@example.com"
                                value={email}
                                onChange={(e) => setEmail(e.target.value)}
                                required
                            />
                        </div>
                    </div>

                    <div className="input-group">
                        <label>Password</label>
                        <div className="input-wrapper">
                            <Lock size={18} className="input-icon" />
                            <input
                                type="password"
                                placeholder="••••••••"
                                value={password}
                                onChange={(e) => setPassword(e.target.value)}
                                required
                            />
                        </div>
                    </div>

                    <button type="submit" className="primary-btn" disabled={loading}>
                        {loading ? <Loader2 className="animate-spin" /> : <><LogIn size={18} /> Sign In</>}
                    </button>
                </form>

                <div className="auth-footer">
                    <p>Don't have an account? <Link to="/register">Create one</Link></p>
                </div>
            </div>

            <style dangerouslySetInnerHTML={{
                __html: `
        .auth-container {
          min-height: 100vh;
          display: flex;
          align-items: center;
          justify-content: center;
          position: relative;
          background: #0a0b0d;
          overflow: hidden;
          padding: 20px;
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
          gap: 20px;
        }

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

        .input-wrapper input {
          width: 100%;
          height: 100%;
          font-size: 15px;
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

        .primary-btn:hover:not(:disabled) {
          transform: translateY(-2px);
          filter: brightness(1.1);
        }

        .primary-btn:disabled {
          opacity: 0.7;
          cursor: not-allowed;
        }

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
      ` }} />
        </div>
    );
};

export default Login;
