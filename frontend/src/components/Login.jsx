import React, { useState } from 'react';
import { Shield, Lock, AlertTriangle } from 'lucide-react';
import { api } from '../utils/api';

function Login({ onLoginSuccess }) {
  const [username, setUsername] = useState('technician');
  const [password, setPassword] = useState('sarathi2026');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!username || !password) {
      setError('Please fill in both fields.');
      return;
    }

    setLoading(true);
    setError('');

    const res = await api.login(username, password);
    setLoading(false);

    if (res.success) {
      onLoginSuccess(res.token, res.username);
    } else {
      setError(res.error || 'Authentication failed. Please check credentials.');
    }
  };

  return (
    <div className="login-screen">
      <div className="glass-card login-card">
        <div style={{ textAlign: 'center', marginBottom: '24px' }}>
          <h1 style={{ fontSize: '2.5rem', marginBottom: '8px' }}>
            <span className="gradient-text">SARATHI</span> VehicleGPT
          </h1>
          <p style={{ color: '#94a3b8', fontSize: '0.95rem' }}>
            Enterprise Diagnostics Portal
          </p>
        </div>

        <h3 style={{ fontSize: '1.25rem', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Shield size={20} color="#00f2fe" />
          <span>Technician Authentication</span>
        </h3>
        <p style={{ color: '#94a3b8', fontSize: '0.9rem', marginBottom: '20px' }}>
          Sign in to access advanced telemetry analyses, multi-agent RAG tools, and isolation recommendations.
        </p>

        {error && (
          <div className="badge badge-critical" style={{ width: '100%', padding: '12px', borderRadius: '8px', marginBottom: '16px', display: 'flex', gap: '8px', textTransform: 'none' }}>
            <AlertTriangle size={16} />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label htmlFor="username">Username</label>
            <input
              id="username"
              type="text"
              className="input-control"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="Enter username"
              disabled={loading}
              required
            />
          </div>

          <div className="form-group" style={{ marginBottom: '24px' }}>
            <label htmlFor="password">Password</label>
            <input
              id="password"
              type="password"
              className="input-control"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter password"
              disabled={loading}
              required
            />
          </div>

          <button 
            type="submit" 
            className="btn btn-primary" 
            style={{ width: '100%', padding: '14px' }}
            disabled={loading}
          >
            {loading ? (
              <span style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <span className="pulsing-dot"></span> Authenticating...
              </span>
            ) : (
              <span style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Lock size={16} /> Sign In
              </span>
            )}
          </button>
        </form>

        <div style={{ textAlign: 'center', marginTop: '24px', fontSize: '0.8rem', color: '#64748b', lineHeight: '1.4' }}>
          Platform environment locked in diagnostic sandbox.<br />
          Default operator: <code>technician</code> / Password: <code>sarathi2026</code>
        </div>
      </div>
    </div>
  );
}

export default Login;
