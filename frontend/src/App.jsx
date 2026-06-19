import React, { useState, useEffect } from 'react';
import { 
  Home, 
  UploadCloud, 
  Activity, 
  Cpu, 
  FileText, 
  ShieldAlert, 
  LogOut, 
  User 
} from 'lucide-react';

import Login from './components/Login';
import Dashboard from './components/Dashboard';
import IngestCenter from './components/IngestCenter';
import SignalExplorer from './components/SignalExplorer';
import AICopilot from './components/AICopilot';
import RCAIsolation from './components/RCAIsolation';
import ReportsInsights from './components/ReportsInsights';

function App() {
  const [token, setToken] = useState(localStorage.getItem('token') || null);
  const [username, setUsername] = useState(localStorage.getItem('username') || '');
  const [activePage, setActivePage] = useState('dashboard');
  
  // Shared global context equivalent to Streamlit session_state
  const [activeVehicleId, setActiveVehicleId] = useState(localStorage.getItem('activeVehicleId') || '');
  const [activeVin, setActiveVin] = useState(localStorage.getItem('activeVin') || '');
  const [lastRcaResult, setLastRcaResult] = useState(null);
  const [lastDiagnosticReport, setLastDiagnosticReport] = useState(null);

  useEffect(() => {
    if (activeVehicleId) {
      localStorage.setItem('activeVehicleId', activeVehicleId);
    } else {
      localStorage.removeItem('activeVehicleId');
    }
  }, [activeVehicleId]);

  useEffect(() => {
    if (activeVin) {
      localStorage.setItem('activeVin', activeVin);
    } else {
      localStorage.removeItem('activeVin');
    }
  }, [activeVin]);

  const handleLoginSuccess = (userToken, loggedInUser) => {
    setToken(userToken);
    setUsername(loggedInUser);
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('username');
    localStorage.removeItem('activeVehicleId');
    localStorage.removeItem('activeVin');
    setToken(null);
    setUsername('');
    setActiveVehicleId('');
    setActiveVin('');
    setLastRcaResult(null);
    setLastDiagnosticReport(null);
    setActivePage('dashboard');
  };

  // Guard router routing
  if (!token) {
    return <Login onLoginSuccess={handleLoginSuccess} />;
  }

  const renderActivePage = () => {
    switch (activePage) {
      case 'dashboard':
        return (
          <Dashboard 
            activeVehicleId={activeVehicleId} 
            setActiveVehicleId={setActiveVehicleId} 
            activeVin={activeVin}
            setActiveVin={setActiveVin}
            setLastRcaResult={setLastRcaResult}
            setLastDiagnosticReport={setLastDiagnosticReport}
          />
        );
      case 'ingest':
        return (
          <IngestCenter 
            activeVehicleId={activeVehicleId} 
          />
        );
      case 'explorer':
        return (
          <SignalExplorer 
            activeVehicleId={activeVehicleId} 
          />
        );
      case 'copilot':
        return (
          <AICopilot 
            activeVehicleId={activeVehicleId} 
          />
        );
      case 'rca':
        return (
          <RCAIsolation 
            activeVehicleId={activeVehicleId} 
            lastRcaResult={lastRcaResult}
            setLastRcaResult={setLastRcaResult}
          />
        );
      case 'reports':
        return (
          <ReportsInsights 
            activeVehicleId={activeVehicleId} 
            lastDiagnosticReport={lastDiagnosticReport}
            setLastDiagnosticReport={setLastDiagnosticReport}
          />
        );
      default:
        return <Dashboard />;
    }
  };

  return (
    <div className="app-container">
      {/* Navigation Sidebar */}
      <aside className="sidebar">
        <div className="sidebar-logo">
          <h2><span className="gradient-text">SARATHI</span></h2>
          <span style={{ fontSize: '0.75rem', color: '#64748b', letterSpacing: '0.15em', fontWeight: 600 }}>VEHICLE GPT</span>
        </div>

        <nav className="sidebar-nav">
          <button 
            className={`sidebar-btn ${activePage === 'dashboard' ? 'active' : ''}`}
            onClick={() => setActivePage('dashboard')}
          >
            <Home size={18} />
            <span>Dashboard</span>
          </button>
          
          <button 
            className={`sidebar-btn ${activePage === 'ingest' ? 'active' : ''}`}
            onClick={() => setActivePage('ingest')}
          >
            <UploadCloud size={18} />
            <span>Ingest Center</span>
          </button>

          <button 
            className={`sidebar-btn ${activePage === 'explorer' ? 'active' : ''}`}
            onClick={() => setActivePage('explorer')}
          >
            <Activity size={18} />
            <span>Signal Explorer</span>
          </button>

          <button 
            className={`sidebar-btn ${activePage === 'copilot' ? 'active' : ''}`}
            onClick={() => setActivePage('copilot')}
          >
            <Cpu size={18} />
            <span>AI Copilot</span>
          </button>

          <button 
            className={`sidebar-btn ${activePage === 'rca' ? 'active' : ''}`}
            onClick={() => setActivePage('rca')}
          >
            <ShieldAlert size={18} />
            <span>RCA Isolation</span>
          </button>

          <button 
            className={`sidebar-btn ${activePage === 'reports' ? 'active' : ''}`}
            onClick={() => setActivePage('reports')}
          >
            <FileText size={18} />
            <span>Reports & Insights</span>
          </button>
        </nav>

        <div className="sidebar-footer">
          <div className="active-context-box">
            <div className="active-context-title">
              <User size={12} />
              <span>Active Context</span>
            </div>
            <div className="active-context-item">
              <strong>Operator:</strong> {username || 'technician'}
            </div>
            {activeVehicleId && (
              <div className="active-context-item" title={activeVehicleId}>
                <strong>ID:</strong> {activeVehicleId.substring(0, 8)}...
              </div>
            )}
            {activeVin && (
              <div className="active-context-item" title={activeVin}>
                <strong>VIN:</strong> {activeVin}
              </div>
            )}
          </div>

          <button className="logout-btn" onClick={handleLogout}>
            <LogOut size={16} />
            <span>Log Out</span>
          </button>
        </div>
      </aside>

      {/* Main Panel Content Routing */}
      <main className="main-content">
        {renderActivePage()}
      </main>
    </div>
  );
}

export default App;
