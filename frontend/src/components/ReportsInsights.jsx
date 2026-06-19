import React, { useState } from 'react';
import { 
  FileText, 
  Search, 
  Lightbulb, 
  AlertTriangle, 
  CheckCircle, 
  FileJson,
  ChevronDown,
  ChevronUp
} from 'lucide-react';
import { api } from '../utils/api';

function ReportsInsights({ activeVehicleId }) {
  const [activeTab, setActiveTab] = useState('history');
  
  // Tab 1: Historical Reports State
  const [vehicleId, setVehicleId] = useState(activeVehicleId || '');
  const [reportsList, setReportsList] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState('');
  const [expandedReports, setExpandedReports] = useState({});

  // Tab 2: Insights Generator State
  const defaultSampleDataset = {
    vin: "VIN_MOCK_12345",
    fault_codes: ["P0300", "P0171"],
    telemetry_summary: {
      engine_speed: { min: 780, max: 4200, avg: 2450, unit: "RPM" },
      coolant_temp: { min: 82, max: 104, avg: 92, unit: "°C" },
      battery_voltage: { min: 11.1, max: 14.2, avg: 12.7, unit: "V" }
    }
  };
  
  const [datasetJson, setDatasetJson] = useState(JSON.stringify(defaultSampleDataset, null, 2));
  const [insightsLoading, setInsightsLoading] = useState(false);
  const [insightsResult, setInsightsResult] = useState(null);
  const [insightsError, setInsightsError] = useState('');

  const handleFetchReports = async (e) => {
    e.preventDefault();
    if (!vehicleId.trim()) {
      setHistoryError('Please specify a target Vehicle ID.');
      return;
    }

    setHistoryLoading(true);
    setHistoryError('');
    setReportsList([]);
    setExpandedReports({});

    const res = await api.getReports(vehicleId);
    setHistoryLoading(false);

    if (res.success) {
      setReportsList(res.data || []);
      if (res.data?.length > 0) {
        // Expand the first report by default
        setExpandedReports({ 0: true });
      }
    } else {
      setHistoryError(res.error || 'Failed to fetch reports.');
    }
  };

  const toggleReport = (idx) => {
    setExpandedReports(prev => ({
      ...prev,
      [idx]: !prev[idx]
    }));
  };

  const handleGenerateInsights = async (e) => {
    e.preventDefault();
    setInsightsError('');
    setInsightsResult(null);

    let parsedDataset;
    try {
      parsedDataset = JSON.parse(datasetJson);
    } catch (err) {
      setInsightsError(`Invalid JSON payload: ${err.message}`);
      return;
    }

    setInsightsLoading(true);
    const res = await api.generateInsights(parsedDataset);
    setInsightsLoading(false);

    if (res.success) {
      setInsightsResult(res.data);
    } else {
      setInsightsError(res.error || 'Failed to compile executive insights.');
    }
  };

  const getRiskBadgeClass = (severity) => {
    const s = (severity || '').toUpperCase();
    if (s === 'HIGH' || s === 'CRITICAL') return 'badge-critical';
    if (s === 'MEDIUM' || s === 'WARNING') return 'badge-warning';
    return 'badge-normal';
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      {/* Header Banner */}
      <div className="header-banner" style={{ borderLeftColor: '#ec4899' }}>
        <h1 style={{ display: 'flex', alignItems: 'center', gap: '10px', margin: 0 }}>
          <span className="pulsing-dot" style={{ backgroundColor: '#ec4899' }}></span>
          <span>Diagnostic Reports & Insights</span>
        </h1>
        <p style={{ margin: '5px 0 0 0', color: '#94a3b8' }}>
          Review historical vehicle logs, search database reports, and compile telemetry datasets into executive insights.
        </p>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '12px', borderBottom: '1px solid var(--border-color)', marginBottom: '24px' }}>
        <button 
          className={`sidebar-btn ${activeTab === 'history' ? 'active' : ''}`}
          style={{ width: 'auto', borderRadius: '8px 8px 0 0', borderLeft: 'none', borderBottom: activeTab === 'history' ? '2px solid var(--color-primary)' : 'none', padding: '12px 24px' }}
          onClick={() => setActiveTab('history')}
        >
          <span>📋 Retrieve Historical Reports</span>
        </button>
        <button 
          className={`sidebar-btn ${activeTab === 'insights' ? 'active' : ''}`}
          style={{ width: 'auto', borderRadius: '8px 8px 0 0', borderLeft: 'none', borderBottom: activeTab === 'insights' ? '2px solid var(--color-primary)' : 'none', padding: '12px 24px' }}
          onClick={() => setActiveTab('insights')}
        >
          <span>💡 Telemetry Insights Generator</span>
        </button>
      </div>

      {/* Tab Panels */}
      {activeTab === 'history' ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          <div className="glass-card" style={{ margin: 0 }}>
            <h3 style={{ marginBottom: '8px' }}>Query Saved Reports</h3>
            <p style={{ color: '#94a3b8', marginBottom: '20px', fontSize: '0.9rem' }}>
              Enter a Vehicle ID below to fetch and render historical diagnostics reports stored in the database.
            </p>

            <form onSubmit={handleFetchReports} style={{ display: 'flex', gap: '12px', maxWidth: '600px' }}>
              <input 
                type="text" 
                className="input-control" 
                value={vehicleId} 
                onChange={(e) => setVehicleId(e.target.value)} 
                placeholder="Enter Target Vehicle UUID"
                required
                disabled={historyLoading}
              />
              <button type="submit" className="btn btn-primary" disabled={historyLoading || !vehicleId.trim()}>
                {historyLoading ? 'Fetching...' : 'Fetch Records'}
              </button>
            </form>
          </div>

          {historyError && (
            <div className="badge badge-critical" style={{ padding: '16px', borderRadius: '12px', display: 'flex', gap: '8px', textTransform: 'none' }}>
              <AlertTriangle size={18} />
              <span>{historyError}</span>
            </div>
          )}

          {reportsList.length === 0 && !historyLoading && !historyError && (
            <div className="glass-card" style={{ textAlign: 'center', padding: '60px 20px', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '12px' }}>
              <FileText size={40} color="#475569" />
              <strong style={{ color: '#cbd5e1' }}>No reports loaded</strong>
              <p style={{ color: '#64748b', fontSize: '0.9rem', maxWidth: '350px', margin: 0 }}>
                Submit a valid vehicle UUID above to extract all historical records saved for that chassis.
              </p>
            </div>
          )}

          {historyLoading && (
            <div className="glass-card" style={{ textAlign: 'center', padding: '60px 20px', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '12px' }}>
              <span className="pulsing-dot" style={{ backgroundColor: '#ec4899' }}></span>
              <h3>Fetching report logs from database...</h3>
            </div>
          )}

          {reportsList.length > 0 && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <div className="badge badge-normal" style={{ alignSelf: 'flex-start', padding: '8px 16px', borderRadius: '8px', textTransform: 'none' }}>
                <CheckCircle size={14} style={{ marginRight: '6px' }} />
                <span>Retrieved {reportsList.length} diagnostic records.</span>
              </div>

              {reportsList.map((rep, idx) => {
                const isExpanded = !!expandedReports[idx];
                const date = rep.created_at ? new Date(rep.created_at).toLocaleString() : 'Unknown Date';
                return (
                  <div key={idx} className="glass-card" style={{ margin: 0, padding: '16px' }}>
                    <div 
                      style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', cursor: 'pointer' }}
                      onClick={() => toggleReport(idx)}
                    >
                      <strong style={{ color: '#f8fafc', fontSize: '0.95rem' }}>
                        📄 {rep.title || 'DIAGNOSTIC REPORT'} — <span style={{ color: '#94a3b8', fontWeight: 'normal' }}>{date}</span>
                      </strong>
                      {isExpanded ? <ChevronUp size={16} color="#64748b" /> : <ChevronDown size={16} color="#64748b" />}
                    </div>

                    {isExpanded && (
                      <div style={{ marginTop: '16px', borderTop: '1px solid rgba(255,255,255,0.06)', paddingTop: '16px', display: 'flex', flexDirection: 'column', gap: '14px' }}>
                        <div>
                          <span style={{ fontSize: '0.8rem', color: '#64748b', display: 'block' }}>Report ID</span>
                          <code style={{ background: 'rgba(0,0,0,0.3)', padding: '2px 8px', borderRadius: '4px', fontSize: '0.85rem', color: '#cbd5e1' }}>{rep.id}</code>
                        </div>

                        <div>
                          <strong style={{ color: '#cbd5e1', display: 'block', marginBottom: '4px' }}>Executive Summary:</strong>
                          <p style={{ color: '#94a3b8', fontSize: '0.95rem', lineHeight: '1.5' }}>{rep.summary}</p>
                        </div>

                        <div>
                          <strong style={{ color: '#cbd5e1', display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '8px' }}>
                            <FileJson size={14} />
                            <span>Structured Content Output:</span>
                          </strong>
                          <pre style={{ backgroundColor: 'rgba(0,0,0,0.3)', padding: '14px', borderRadius: '8px', fontFamily: 'monospace', fontSize: '0.85rem', overflowX: 'auto', color: '#cbd5e1', margin: 0 }}>
                            {JSON.stringify(rep.content || {}, null, 2)}
                          </pre>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          <div className="glass-card" style={{ margin: 0 }}>
            <h3 style={{ marginBottom: '8px' }}>Run Raw Dataset Insights Analysis</h3>
            <p style={{ color: '#94a3b8', marginBottom: '20px', fontSize: '0.9rem' }}>
              Submit a structured telemetry summary and fault codes dataset to run direct insights generation using the Vehicle Insights Agent.
            </p>

            {insightsError && (
              <div className="badge badge-critical" style={{ width: '100%', padding: '12px 16px', borderRadius: '8px', marginBottom: '16px', display: 'flex', gap: '8px', textTransform: 'none' }}>
                <AlertTriangle size={16} />
                <span>{insightsError}</span>
              </div>
            )}

            <form onSubmit={handleGenerateInsights} style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div className="form-group">
                <label>Telemetry Dataset (JSON format)</label>
                <textarea 
                  className="input-control" 
                  rows="12"
                  value={datasetJson} 
                  onChange={(e) => setDatasetJson(e.target.value)}
                  placeholder="Enter JSON dataset"
                  disabled={insightsLoading}
                  style={{ fontFamily: 'monospace', fontSize: '0.9rem' }}
                />
              </div>

              <button 
                type="submit" 
                className="btn btn-primary"
                disabled={insightsLoading || !datasetJson.trim()}
                style={{ alignSelf: 'flex-start' }}
              >
                {insightsLoading ? (
                  <>
                    <span className="pulsing-dot"></span> Analyzing dataset...
                  </>
                ) : (
                  <>
                    <Lightbulb size={16} /> Generate Executive Insights
                  </>
                )}
              </button>
            </form>
          </div>

          {insightsResult && !insightsLoading && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
              {/* Executive Summary */}
              <div className="glass-card" style={{ margin: 0 }}>
                <h3 style={{ color: '#ec4899', marginBottom: '12px' }}>Executive Summary</h3>
                <p style={{ color: '#cbd5e1', fontSize: '1.05rem', lineHeight: '1.6', margin: 0 }}>
                  {insightsResult.executive_summary}
                </p>
              </div>

              {/* Grid for findings and risk indicators */}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
                <div className="glass-card" style={{ margin: 0 }}>
                  <h3 style={{ color: '#00f2fe', marginBottom: '16px' }}>Key Diagnostic Findings</h3>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                    {insightsResult.key_findings?.length > 0 ? (
                      insightsResult.key_findings.map((f, idx) => (
                        <div key={idx} style={{ fontSize: '0.95rem', color: '#cbd5e1', borderBottom: '1px solid rgba(255,255,255,0.03)', paddingBottom: '8px' }}>
                          <strong>• {f.parameter}:</strong> {f.observation} <span style={{ color: '#64748b', fontSize: '0.85rem' }}>(Evidence: <code>{f.evidence}</code>)</span>
                        </div>
                      ))
                    ) : (
                      <p style={{ color: '#64748b', fontStyle: 'italic' }}>*No findings isolated.*</p>
                    )}
                  </div>
                </div>

                <div className="glass-card" style={{ margin: 0 }}>
                  <h3 style={{ color: '#ef4444', marginBottom: '16px' }}>Flagged Risk Indicators</h3>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                    {insightsResult.risk_indicators?.length > 0 ? (
                      insightsResult.risk_indicators.map((r, idx) => (
                        <div key={idx} style={{ fontSize: '0.95rem', color: '#cbd5e1', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                            <span className={`badge ${getRiskBadgeClass(r.severity)}`} style={{ padding: '2px 8px', fontSize: '0.7rem' }}>
                              {r.severity}
                            </span>
                            <strong>{r.description}</strong>
                          </div>
                          <span style={{ fontSize: '0.85rem', color: '#64748b', paddingLeft: '8px', borderLeft: '2px solid rgba(255,255,255,0.1)' }}>
                            Trigger: {r.trigger_data}
                          </span>
                        </div>
                      ))
                    ) : (
                      <p style={{ color: '#10b981', fontStyle: 'italic' }}>✅ *No risk flags raised.*</p>
                    )}
                  </div>
                </div>
              </div>

              {/* Recommendations */}
              <div className="glass-card" style={{ margin: 0 }}>
                <h3 style={{ color: '#10b981', marginBottom: '12px' }}>Insight Recommendations</h3>
                <ol style={{ paddingLeft: '20px', color: '#cbd5e1', fontSize: '0.95rem', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  {insightsResult.recommendations?.length > 0 ? (
                    insightsResult.recommendations.map((rec, idx) => (
                      <li key={idx}><strong>{rec}</strong></li>
                    ))
                  ) : (
                    <li style={{ listStyleType: 'none', paddingLeft: 0, color: '#64748b' }}>*No recommendations generated.*</li>
                  )}
                </ol>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default ReportsInsights;
