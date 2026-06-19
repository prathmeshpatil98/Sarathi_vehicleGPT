import React, { useState } from 'react';
import { 
  Play, 
  Settings, 
  HelpCircle, 
  CheckCircle, 
  AlertTriangle, 
  TrendingUp, 
  BookOpen, 
  FileText,
  Workflow
} from 'lucide-react';
import { api } from '../utils/api';

// Generate a random UUID-like string
const generateUUID = () => {
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
    const r = Math.random() * 16 | 0, v = c === 'x' ? r : (r & 0x3 | 0x8);
    return v.toString(16);
  });
};

function Dashboard({ 
  activeVehicleId, 
  setActiveVehicleId, 
  activeVin, 
  setActiveVin,
  setLastRcaResult,
  setLastDiagnosticReport
}) {
  const [vehicleId, setVehicleId] = useState(activeVehicleId || generateUUID());
  const [faultCodes, setFaultCodes] = useState('P0300, P0171');
  
  // Execution loading states
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [statusText, setStatusText] = useState('');
  
  // Local result display state
  const [resultData, setResultData] = useState(null);
  const [errorMsg, setErrorMsg] = useState('');
  const [refOpen, setRefOpen] = useState(false);

  const handleRunDiagnostics = async () => {
    if (!vehicleId.trim()) {
      setErrorMsg('Please enter a valid Vehicle ID.');
      return;
    }

    setLoading(true);
    setErrorMsg('');
    setResultData(null);
    setActiveVehicleId(vehicleId);

    const parsedCodes = faultCodes.split(',').map(c => c.trim().toUpperCase()).filter(Boolean);

    // Simulate stepping progression
    setProgress(15);
    setStatusText('Step 1/4: Initializing shared workflow state...');
    
    await new Promise(r => setTimeout(r, 400));
    setProgress(40);
    setStatusText('Step 2/4: Crawling vehicle telemetry logs & DTC records...');
    
    await new Promise(r => setTimeout(r, 500));
    setProgress(70);
    setStatusText('Step 3/4: Invoking Diagnostic Health Report Agent...');
    
    await new Promise(r => setTimeout(r, 600));
    setProgress(90);
    setStatusText('Step 4/4: Executing LLM Root Cause Analysis and Confidence Scoring...');
    
    await new Promise(r => setTimeout(r, 400));

    // Call API
    const res = await api.runDiagnostics(vehicleId, parsedCodes);
    setProgress(100);
    setLoading(false);

    if (res.success) {
      const data = res.data;
      setResultData(data);
      setActiveVin(data.vin || 'UNKNOWN VIN');
      setLastRcaResult(data.rca_result || null);
      setLastDiagnosticReport(data.diagnostic_report || null);
    } else {
      setErrorMsg(res.error || 'Diagnostics execution failed.');
    }
  };

  const getSeverityBadgeClass = (severity) => {
    const s = (severity || '').toUpperCase();
    if (s === 'HIGH' || s === 'CRITICAL') return 'badge-critical';
    if (s === 'MEDIUM' || s === 'WARNING') return 'badge-warning';
    return 'badge-normal';
  };

  const getHealthScoreColor = (score) => {
    if (score < 50) return '#ef4444';
    if (score < 75) return '#f59e0b';
    return '#10b981';
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      {/* Page Header */}
      <div className="header-banner">
        <h1 style={{ display: 'flex', alignItems: 'center', gap: '10px', margin: 0 }}>
          <span className="pulsing-dot normal"></span>
          <span>Technician Diagnostic Dashboard</span>
        </h1>
        <p style={{ margin: '5px 0 0 0', color: '#94a3b8' }}>
          Multi-Agent diagnostic run center, fault logs evaluation, and active vehicle telemetry tracking.
        </p>
      </div>

      {/* Online Status Cards */}
      <div className="metrics-grid">
        <div className="metric-card">
          <div className="metric-lbl">Diagnostics Hub Status</div>
          <div className="metric-val" style={{ color: '#10b981' }}>ONLINE</div>
        </div>
        <div className="metric-card">
          <div className="metric-lbl">Agent Ingestion Engine</div>
          <div className="metric-val" style={{ color: '#00f2fe' }}>READY</div>
        </div>
        <div className="metric-card">
          <div className="metric-lbl">Knowledge Base Status</div>
          <div className="metric-val" style={{ color: '#00f2fe' }}>SYNCED</div>
        </div>
      </div>

      {/* Two Column Layout */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 2fr', gap: '24px', flexGrow: 1 }}>
        {/* Left triggers column */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          <div className="glass-card">
            <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px', borderBottom: '1px solid rgba(255,255,255,0.06)', paddingBottom: '12px', marginBottom: '16px' }}>
              <Workflow size={18} color="#00f2fe" />
              <span>Diagnostics Setup</span>
            </h3>
            <p style={{ color: '#94a3b8', fontSize: '0.9rem', marginBottom: '20px' }}>
              Trigger the multi-agent diagnostics to crawl telemetry, construct health reports, and isolate root causes.
            </p>

            <div className="form-group">
              <label>Vehicle ID (UUID)</label>
              <input 
                type="text" 
                className="input-control" 
                value={vehicleId} 
                onChange={(e) => setVehicleId(e.target.value)}
                placeholder="UUID format"
                disabled={loading}
              />
              <span style={{ fontSize: '0.75rem', color: '#64748b' }}>
                Unique UUID associated with the target vehicle telemetry logs.
              </span>
            </div>

            <div className="form-group" style={{ marginBottom: '24px' }}>
              <label>Active DTC Fault Codes</label>
              <textarea 
                className="input-control" 
                rows="3"
                value={faultCodes} 
                onChange={(e) => setFaultCodes(e.target.value)}
                placeholder="e.g. P0300, P0171 (comma-separated)"
                disabled={loading}
                style={{ resize: 'none', fontFamily: 'monospace' }}
              />
              <span style={{ fontSize: '0.75rem', color: '#64748b' }}>
                Active Diagnostic Trouble Codes from the OBD bus.
              </span>
            </div>

            <button 
              className="btn btn-primary" 
              style={{ width: '100%' }}
              onClick={handleRunDiagnostics}
              disabled={loading}
            >
              <Play size={16} fill="#070a13" />
              <span>Initiate Diagnostic Workflow</span>
            </button>
          </div>

          {/* Quick reference guide card */}
          <div className="glass-card">
            <div 
              style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', cursor: 'pointer' }}
              onClick={() => setRefOpen(!refOpen)}
            >
              <h4 style={{ margin: 0, display: 'flex', alignItems: 'center', gap: '8px' }}>
                <HelpCircle size={16} color="#94a3b8" />
                <span>OBD Trouble Codes Guide</span>
              </h4>
              <span style={{ fontSize: '0.8rem', color: '#00f2fe' }}>{refOpen ? 'Hide' : 'Show'}</span>
            </div>

            {refOpen && (
              <div style={{ marginTop: '16px', borderTop: '1px solid rgba(255,255,255,0.06)', paddingTop: '12px', fontSize: '0.85rem', color: '#cbd5e1', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <strong>P0300</strong> <span>Random Cylinder Misfire</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <strong>P0171</strong> <span>System Too Lean (Bank 1)</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <strong>P0115</strong> <span>Coolant Temp Malfunction</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <strong>P0500</strong> <span>Vehicle Speed Malfunction</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <strong>P0562</strong> <span>System Voltage Low</span>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Right result column */}
        <div style={{ overflowY: 'auto' }}>
          {errorMsg && (
            <div className="badge badge-critical" style={{ width: '100%', padding: '16px', borderRadius: '12px', marginBottom: '20px', display: 'flex', gap: '10px', textTransform: 'none' }}>
              <AlertTriangle size={18} />
              <span style={{ fontSize: '0.95rem' }}>{errorMsg}</span>
            </div>
          )}

          {loading && (
            <div className="glass-card" style={{ display: 'flex', flexDirection: 'column', gap: '16px', padding: '40px 20px', alignItems: 'center', textAlign: 'center' }}>
              <h3 style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <span className="pulsing-dot"></span>
                <span>Executing Agents Workflow...</span>
              </h3>
              <p style={{ color: '#94a3b8', fontSize: '0.9rem' }}>{statusText}</p>
              
              {/* Progress bar */}
              <div style={{ width: '100%', maxWidth: '400px', height: '6px', backgroundColor: 'rgba(255,255,255,0.08)', borderRadius: '10px', overflow: 'hidden', marginTop: '8px' }}>
                <div style={{ width: `${progress}%`, height: '100%', background: 'linear-gradient(90deg, #00f2fe, #4facfe)', transition: 'width 0.3s ease' }}></div>
              </div>
              <span style={{ fontSize: '0.85rem', color: '#64748b' }}>Progress: {progress}%</span>
            </div>
          )}

          {!loading && !resultData && !errorMsg && (
            <div className="glass-card" style={{ textAlign: 'center', padding: '80px 20px', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '16px' }}>
              <Workflow size={48} color="#475569" />
              <h3 style={{ color: '#cbd5e1', margin: 0 }}>Awaiting Workflow Initiation</h3>
              <p style={{ color: '#64748b', maxWidth: '450px', margin: 0, fontSize: '0.95rem', lineHeight: '1.5' }}>
                Specify target vehicle UUID and fault trouble codes on the left panel, and click "Initiate Diagnostic Workflow" to execute telemetry crawls, health assessments, and RCA.
              </p>
            </div>
          )}

          {resultData && !loading && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
              {/* Severity Banner */}
              <div className={`badge ${getSeverityBadgeClass(resultData.diagnostic_report?.severity_level)}`} style={{ display: 'flex', width: '100%', padding: '12px 20px', fontSize: '1rem', borderRadius: '10px', textTransform: 'uppercase', justifyContent: 'center' }}>
                <AlertTriangle size={18} />
                <span>Vehicle Status: {resultData.diagnostic_report?.severity_level || 'UNKNOWN'}</span>
              </div>

              {/* Overall Health Score Card */}
              {resultData.vehicle_health && (
                <div className="glass-card" style={{ borderLeft: `5px solid ${getHealthScoreColor(resultData.vehicle_health.overall_score)}` }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                    <h3 style={{ margin: 0, fontSize: '1.2rem' }}>Overall Vehicle Health</h3>
                    <span style={{ fontSize: '1.6rem', fontWeight: 'bold', color: getHealthScoreColor(resultData.vehicle_health.overall_score) }}>
                      {resultData.vehicle_health.overall_score?.toFixed(1)} / 100
                    </span>
                  </div>
                  <p style={{ color: '#94a3b8', fontSize: '0.95rem', lineHeight: '1.5', margin: 0 }}>
                    {resultData.vehicle_health.summary}
                  </p>
                </div>
              )}

              {/* Main Diagnostic Report Card */}
              <div className="glass-card">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid rgba(255,255,255,0.08)', paddingBottom: '12px', marginBottom: '16px' }}>
                  <h3 style={{ color: '#00f2fe', margin: 0, fontSize: '1.25rem' }}>
                    {resultData.diagnostic_report?.title || 'VEHICLE DIAGNOSTIC HEALTH REPORT'}
                  </h3>
                  <span style={{ fontFamily: 'monospace', color: '#94a3b8', fontSize: '0.85rem' }}>
                    VIN: {resultData.vin}
                  </span>
                </div>
                <h4 style={{ color: '#cbd5e1', marginBottom: '8px', fontSize: '1.05rem' }}>Executive Summary</h4>
                <p style={{ color: '#94a3b8', fontSize: '0.95rem', lineHeight: '1.5', margin: 0 }}>
                  {resultData.diagnostic_report?.summary}
                </p>
              </div>

              {/* Issues & Subsystems check grid */}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
                <div className="glass-card" style={{ height: '100%', margin: 0 }}>
                  <h4 style={{ color: '#cbd5e1', borderBottom: '1px solid rgba(255,255,255,0.06)', paddingBottom: '8px', marginBottom: '12px' }}>
                    Detected Faults
                  </h4>
                  <ul style={{ paddingLeft: '16px', color: '#cbd5e1', fontSize: '0.95rem', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    {resultData.diagnostic_report?.critical_issues?.length > 0 ? (
                      resultData.diagnostic_report.critical_issues.map((issue, idx) => (
                        <li key={idx} style={{ color: '#f43f5e' }}>⚠️ {issue}</li>
                      ))
                    ) : (
                      <li style={{ color: '#10b981', listStyleType: 'none', paddingLeft: 0 }}>✅ No critical issues reported.</li>
                    )}
                  </ul>
                </div>

                <div className="glass-card" style={{ height: '100%', margin: 0 }}>
                  <h4 style={{ color: '#cbd5e1', borderBottom: '1px solid rgba(255,255,255,0.06)', paddingBottom: '8px', marginBottom: '12px' }}>
                    Subsystems Overview
                  </h4>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                    {resultData.vehicle_health?.subsystems ? (
                      Object.entries(resultData.vehicle_health.subsystems).map(([sys, detail], idx) => {
                        const status = (detail.status || 'Good').toUpperCase();
                        const score = detail.score || 100;
                        const badgeClass = status === 'GOOD' ? 'badge-normal' : (status === 'WARNING' || status === 'DEGRADED' ? 'badge-warning' : 'badge-critical');
                        return (
                          <div key={idx} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.9rem' }}>
                            <span style={{ color: '#cbd5e1' }}>{sys.charAt(0).toUpperCase() + sys.slice(1)}</span>
                            <span className={`badge ${badgeClass}`} style={{ fontSize: '0.75rem', padding: '2px 8px' }}>{status} ({score}%)</span>
                          </div>
                        );
                      })
                    ) : (
                      resultData.diagnostic_report?.system_status && Object.entries(resultData.diagnostic_report.system_status).map(([sys, status], idx) => {
                        const s = String(status).toUpperCase();
                        const badgeClass = s === 'GOOD' || s === 'HEALTHY' ? 'badge-normal' : (s === 'WARNING' || s === 'DEGRADED' ? 'badge-warning' : 'badge-critical');
                        return (
                          <div key={idx} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.9rem' }}>
                            <span style={{ color: '#cbd5e1' }}>{sys.replace(/_/g, ' ')}</span>
                            <span className={`badge ${badgeClass}`} style={{ fontSize: '0.75rem', padding: '2px 8px' }}>{s}</span>
                          </div>
                        );
                      })
                    )}
                  </div>
                </div>
              </div>

              {/* RCA isolating summary */}
              {resultData.rca_result && (
                <div className="glass-card">
                  <h4 style={{ color: '#cbd5e1', borderBottom: '1px solid rgba(255,255,255,0.06)', paddingBottom: '8px', marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <TrendingUp size={16} color="#00f2fe" />
                    <span>Isolated Root Cause</span>
                  </h4>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div>
                      <div style={{ color: '#94a3b8', fontSize: '0.85rem', marginBottom: '4px' }}>
                        DTC code: <code style={{ color: '#f8fafc', background: 'rgba(0,0,0,0.3)', padding: '2px 6px', borderRadius: '4px' }}>{resultData.rca_result.primary_fault_code}</code>
                      </div>
                      <div style={{ fontSize: '1rem', color: '#f8fafc', fontWeight: '500' }}>
                        {resultData.rca_result.root_cause}
                      </div>
                    </div>
                    <div style={{ textAlign: 'center' }}>
                      <div style={{ fontSize: '1.4rem', fontWeight: 'bold', color: '#00f2fe' }}>
                        {Math.round(parseFloat(resultData.rca_result.confidence_score || 0) * 100)}%
                      </div>
                      <div style={{ fontSize: '0.75rem', color: '#64748b' }}>Confidence</div>
                    </div>
                  </div>
                </div>
              )}

              {/* RAG Reference lookup guidelines */}
              {resultData.rag_manual_reference?.answer && (
                <div className="glass-card">
                  <h4 style={{ color: '#cbd5e1', borderBottom: '1px solid rgba(255,255,255,0.06)', paddingBottom: '8px', marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <BookOpen size={16} color="#00f2fe" />
                    <span>Technical Manual Guidelines (RAG)</span>
                  </h4>
                  <div style={{ fontSize: '0.9rem', color: '#64748b', marginBottom: '8px' }}>
                    Search Query: <em>"{resultData.rag_manual_reference.query}"</em>
                  </div>
                  <p style={{ color: '#cbd5e1', fontSize: '0.95rem', lineHeight: '1.5', marginBottom: '12px' }}>
                    {resultData.rag_manual_reference.answer}
                  </p>
                  
                  {resultData.rag_manual_reference.citations?.length > 0 && (
                    <div style={{ borderTop: '1px dashed rgba(255,255,255,0.06)', paddingTop: '10px' }}>
                      <span style={{ fontSize: '0.85rem', color: '#64748b', fontWeight: 'bold' }}>Referenced Sources:</span>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', marginTop: '6px' }}>
                        {resultData.rag_manual_reference.citations.map((c, idx) => (
                          <div key={idx} style={{ fontSize: '0.8rem', color: '#94a3b8' }}>
                            <strong>[{c.id}] {c.source_type?.toUpperCase()}:</strong> <code>{c.filename}</code>
                            <div style={{ fontStyle: 'italic', paddingLeft: '8px', borderLeft: '2px solid rgba(255,255,255,0.1)', color: '#64748b', marginTop: '2px' }}>
                              "{c.snippet}"
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default Dashboard;
