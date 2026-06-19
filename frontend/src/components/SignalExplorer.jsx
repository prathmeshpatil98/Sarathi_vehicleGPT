import React, { useState } from 'react';
import { 
  Activity, 
  Search, 
  TrendingUp, 
  TrendingDown, 
  Minus, 
  AlertOctagon, 
  Lightbulb, 
  Wrench, 
  Database,
  ChevronDown,
  ChevronUp
} from 'lucide-react';
import { 
  ResponsiveContainer, 
  LineChart, 
  Line, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  BarChart, 
  Bar, 
  ScatterChart, 
  Scatter 
} from 'recharts';
import { api } from '../utils/api';

function SignalExplorer() {
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [errorMsg, setErrorMsg] = useState('');
  const [expandedSteps, setExpandedSteps] = useState({});

  const handleQuerySubmit = async (e) => {
    e.preventDefault();
    if (!question.trim()) {
      setErrorMsg('Please enter a query question.');
      return;
    }

    setLoading(true);
    setErrorMsg('');
    setResult(null);
    setExpandedSteps({});

    const res = await api.querySignals(question);
    setLoading(false);

    if (res.success) {
      setResult(res.data);
    } else {
      setErrorMsg(res.error || 'Query Pipeline execution failed.');
    }
  };

  const toggleStep = (idx) => {
    setExpandedSteps(prev => ({
      ...prev,
      [idx]: !prev[idx]
    }));
  };

  // Helper to extract rows to plot
  const getChartData = (queryResult) => {
    const stepResults = queryResult?.step_results || [];
    // Loop in reverse order to find the last array result
    for (let i = stepResults.length - 1; i >= 0; i--) {
      const res = stepResults[i].results;
      if (Array.isArray(res) && res.length > 0) {
        // Sort by timestamp if it exists in fields
        const sample = res[0];
        const timeKey = Object.keys(sample).find(k => ['timestamp', 'time', 'created_at'].includes(k.toLowerCase()));
        if (timeKey) {
          return [...res].sort((a, b) => new Date(a[timeKey]) - new Date(b[timeKey]));
        }
        return res;
      }
    }
    return null;
  };

  const getTrendIcon = (direction) => {
    const d = (direction || '').toUpperCase();
    if (d === 'UPWARD') return <TrendingUp size={16} style={{ color: 'var(--color-primary)' }} />;
    if (d === 'DOWNWARD') return <TrendingDown size={16} style={{ color: 'var(--color-secondary)' }} />;
    return <Minus size={16} style={{ color: 'var(--color-text-muted)' }} />;
  };

  const getAnomColor = (severity) => {
    const s = (severity || '').toUpperCase();
    return s === 'HIGH' || s === 'CRITICAL' ? '#ef4444' : '#f59e0b';
  };

  const renderAutomatedChart = (vis, chartData) => {
    const config = vis.chart_configuration || {};
    const type = vis.visualization_type || 'line_chart';
    const xKey = config.x_column;
    const yKey = config.y_columns?.[0] || Object.keys(chartData[0] || {}).find(k => k !== xKey);

    if (!xKey || !yKey) {
      return <p style={{ color: 'var(--color-text-muted)', fontStyle: 'italic' }}>Could not resolve chart axes.</p>;
    }

    // Format dates nicely on the X axis if they are timestamps
    const sampleVal = chartData[0]?.[xKey];
    const isTime = typeof sampleVal === 'string' && !isNaN(Date.parse(sampleVal));
    
    const formatXAxis = (tick) => {
      if (isTime) {
        const date = new Date(tick);
        return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
      }
      return String(tick);
    };

    return (
      <div style={{ height: '350px', width: '100%', marginTop: '16px' }}>
        <h4 style={{ color: '#cbd5e1', marginBottom: '16px', textAlign: 'center' }}>
          {config.title || 'Telemetry Plot'}
        </h4>
        <ResponsiveContainer width="100%" height="100%">
          {type === 'bar_chart' ? (
            <BarChart data={chartData} margin={{ top: 10, right: 30, left: 10, bottom: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey={xKey} stroke="#64748b" tickFormatter={formatXAxis} style={{ fontSize: '11px' }} />
              <YAxis stroke="#64748b" style={{ fontSize: '11px' }} />
              <Tooltip 
                contentStyle={{ backgroundColor: 'var(--bg-sidebar)', borderColor: 'var(--border-color)', color: '#fff', borderRadius: '8px' }} 
              />
              <Bar dataKey={yKey} fill="url(#colorPrimaryGrad)" radius={[4, 4, 0, 0]} />
              <defs>
                <linearGradient id="colorPrimaryGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#00f2fe" stopOpacity={0.8}/>
                  <stop offset="95%" stopColor="#00f2fe" stopOpacity={0.1}/>
                </linearGradient>
              </defs>
            </BarChart>
          ) : type === 'scatter_plot' ? (
            <ScatterChart data={chartData} margin={{ top: 10, right: 30, left: 10, bottom: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey={xKey} stroke="#64748b" tickFormatter={formatXAxis} style={{ fontSize: '11px' }} />
              <YAxis stroke="#64748b" style={{ fontSize: '11px' }} />
              <Tooltip 
                contentStyle={{ backgroundColor: 'var(--bg-sidebar)', borderColor: 'var(--border-color)', color: '#fff', borderRadius: '8px' }} 
              />
              <Scatter dataKey={yKey} fill="#00f2fe" line={{ stroke: '#4facfe', strokeWidth: 1 }} />
            </ScatterChart>
          ) : (
            <LineChart data={chartData} margin={{ top: 10, right: 30, left: 10, bottom: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey={xKey} stroke="#64748b" tickFormatter={formatXAxis} style={{ fontSize: '11px' }} />
              <YAxis stroke="#64748b" style={{ fontSize: '11px' }} />
              <Tooltip 
                contentStyle={{ backgroundColor: 'var(--bg-sidebar)', borderColor: 'var(--border-color)', color: '#fff', borderRadius: '8px' }} 
              />
              <Line type="monotone" dataKey={yKey} stroke="#00f2fe" strokeWidth={2} activeDot={{ r: 6 }} dot={false} />
            </LineChart>
          )}
        </ResponsiveContainer>
      </div>
    );
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      {/* Page Header */}
      <div className="header-banner" style={{ borderLeftColor: '#38bdf8' }}>
        <h1 style={{ display: 'flex', alignItems: 'center', gap: '10px', margin: 0 }}>
          <span className="pulsing-dot" style={{ backgroundColor: '#38bdf8' }}></span>
          <span>Signal Explorer & Telemetry Analytics</span>
        </h1>
        <p style={{ margin: '5px 0 0 0', color: '#94a3b8' }}>
          Query and explore numerical telemetry streams using natural language instructions. No SQL required.
        </p>
      </div>

      {/* Query Search Panel */}
      <div className="glass-card">
        <h3 style={{ marginBottom: '8px' }}>Query Telemetry Database</h3>
        <p style={{ color: '#94a3b8', marginBottom: '20px', fontSize: '0.9rem' }}>
          Enter your diagnostic query. The Query Planner Agent will formulate logical database extraction steps to fetch metrics.
        </p>

        <form onSubmit={handleQuerySubmit} style={{ display: 'flex', gap: '12px' }}>
          <div style={{ position: 'relative', flexGrow: 1 }}>
            <Search size={18} color="#64748b" style={{ position: 'absolute', left: '16px', top: '14px' }} />
            <input 
              type="text" 
              className="input-control" 
              value={question} 
              onChange={(e) => setQuestion(e.target.value)} 
              placeholder="e.g. What is the average speed of vehicle a-123?, or Show coolant temperature logs"
              style={{ paddingLeft: '48px' }}
              disabled={loading}
              required
            />
          </div>
          <button type="submit" className="btn btn-primary" disabled={loading || !question.trim()}>
            {loading ? 'Processing...' : 'Run Query'}
          </button>
        </form>
      </div>

      {errorMsg && (
        <div className="badge badge-critical" style={{ width: '100%', padding: '16px', borderRadius: '12px', marginBottom: '20px', display: 'flex', gap: '10px', textTransform: 'none' }}>
          <AlertOctagon size={18} />
          <span style={{ fontSize: '0.95rem' }}>{errorMsg}</span>
        </div>
      )}

      {loading && (
        <div className="glass-card" style={{ display: 'flex', flexDirection: 'column', gap: '12px', padding: '50px 20px', alignItems: 'center', textAlign: 'center' }}>
          <span className="pulsing-dot" style={{ width: '12px', height: '12px' }}></span>
          <h3>Compiling query plan and executing database operations...</h3>
          <p style={{ color: '#94a3b8', fontSize: '0.9rem' }}>Translating natural language constraints into SQL pipeline steps.</p>
        </div>
      )}

      {/* Query Results */}
      {result && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
          {result.success ? (
            <>
              {/* Success Banner */}
              <div className="badge badge-normal" style={{ width: '100%', padding: '12px 20px', fontSize: '0.95rem', borderRadius: '10px', textTransform: 'none' }}>
                <CheckCircle size={16} style={{ marginRight: '6px' }} />
                <span>Query executed successfully: {result.plan_explanation}</span>
              </div>

              {/* Automated Visual intelligence */}
              {result.visualization && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
                  <h3 style={{ margin: 0 }}>📊 Automated Visual Intelligence</h3>

                  {/* 1. KPIs */}
                  {result.visualization.kpis?.length > 0 && (
                    <div className="metrics-grid">
                      {result.visualization.kpis.map((kpi, idx) => (
                        <div key={idx} className="metric-card">
                          <div className="metric-lbl">{kpi.metric}</div>
                          <div className="metric-val" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '6px' }}>
                            <span>{kpi.value} {kpi.unit || ''}</span>
                            {getTrendIcon(kpi.trend_direction)}
                          </div>
                          {kpi.change_percent && (
                            <div style={{ fontSize: '0.85rem', color: parseFloat(kpi.change_percent) >= 0 ? 'var(--color-success)' : 'var(--color-secondary)', marginTop: '4px' }}>
                              {parseFloat(kpi.change_percent) >= 0 ? '+' : ''}{kpi.change_percent}%
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}

                  {/* 2. Custom chart drawing */}
                  {(() => {
                    const chartData = getChartData(result.query_result);
                    if (chartData) {
                      return (
                        <div className="glass-card">
                          {renderAutomatedChart(result.visualization, chartData)}
                        </div>
                      );
                    }
                    return null;
                  })()}

                  {/* 3. Flagged anomalies */}
                  {result.visualization.anomalies?.length > 0 && (
                    <div>
                      <h4 style={{ color: '#cbd5e1', marginBottom: '12px' }}>⚠️ Flagged Telemetry Anomalies</h4>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                        {result.visualization.anomalies.map((anom, idx) => (
                          <div 
                            key={idx} 
                            className="glass-card" 
                            style={{ borderLeft: `4px solid ${getAnomColor(anom.severity)}`, margin: 0, padding: '16px' }}
                          >
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                              <strong style={{ color: '#f8fafc', fontSize: '0.95rem' }}>Signal: <code>{anom.signal}</code></strong>
                              <span className={anom.severity?.toUpperCase() === 'HIGH' || anom.severity?.toUpperCase() === 'CRITICAL' ? 'badge-critical' : 'badge-warning'} style={{ padding: '2px 8px', borderRadius: '20px', fontSize: '0.75rem' }}>
                                {anom.severity}
                              </span>
                            </div>
                            <div style={{ color: '#cbd5e1', fontSize: '0.9rem', marginTop: '6px' }}>{anom.reason}</div>
                            <div style={{ color: '#64748b', fontSize: '0.8rem', marginTop: '6px' }}>
                              Recorded Value: <strong>{anom.value}</strong> at {anom.timestamp}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* 4. Insights & Remediation */}
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
                    <div className="glass-card" style={{ margin: 0 }}>
                      <h4 style={{ color: '#00f2fe', display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px', borderBottom: '1px solid rgba(255,255,255,0.06)', paddingBottom: '8px' }}>
                        <Lightbulb size={16} />
                        <span>AI Synthesis Insights</span>
                      </h4>
                      <ul style={{ paddingLeft: '16px', color: '#cbd5e1', fontSize: '0.9rem', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                        {result.visualization.insights?.length > 0 ? (
                          result.visualization.insights.map((ins, idx) => (
                            <li key={idx}>💡 {ins}</li>
                          ))
                        ) : (
                          <li style={{ listStyleType: 'none', paddingLeft: 0, color: '#64748b' }}>*No insights synthesized.*</li>
                        )}
                      </ul>
                    </div>

                    <div className="glass-card" style={{ margin: 0 }}>
                      <h4 style={{ color: '#00f2fe', display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px', borderBottom: '1px solid rgba(255,255,255,0.06)', paddingBottom: '8px' }}>
                        <Wrench size={16} />
                        <span>Remediation Guidelines</span>
                      </h4>
                      <ul style={{ paddingLeft: '16px', color: '#cbd5e1', fontSize: '0.9rem', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                        {result.visualization.recommendations?.length > 0 ? (
                          result.visualization.recommendations.map((rec, idx) => (
                            <li key={idx}>🔧 <strong>{rec}</strong></li>
                          ))
                        ) : (
                          <li style={{ listStyleType: 'none', paddingLeft: 0, color: '#64748b' }}>*No action recommendations available.*</li>
                        )}
                      </ul>
                    </div>
                  </div>
                </div>
              )}

              {/* Database Execution Logs */}
              <div>
                <h3 style={{ marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Database size={18} color="#64748b" />
                  <span>📋 Database Execution Logs</span>
                </h3>

                <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                  {result.query_result?.step_results?.map((step, idx) => {
                    const isExpanded = !!expandedSteps[idx];
                    return (
                      <div key={idx} className="glass-card" style={{ margin: 0, padding: '16px' }}>
                        <div 
                          style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', cursor: 'pointer' }}
                          onClick={() => toggleStep(idx)}
                        >
                          <strong style={{ color: '#cbd5e1', fontSize: '0.95rem' }}>
                            Step {step.step_index}: {step.operation?.toUpperCase()} on {step.entity?.toUpperCase()}
                          </strong>
                          <span style={{ display: 'flex', alignItems: 'center', gap: '10px', fontSize: '0.85rem', color: '#64748b' }}>
                            <span>Returned {step.count} record(s)</span>
                            {isExpanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
                          </span>
                        </div>

                        {isExpanded && (
                          <div style={{ marginTop: '16px', borderTop: '1px solid rgba(255,255,255,0.06)', paddingTop: '12px' }}>
                            {step.results === null ? (
                              <p style={{ color: '#64748b', fontStyle: 'italic' }}>No data returned.</p>
                            ) : Array.isArray(step.results) ? (
                              step.results.length === 0 ? (
                                <p style={{ color: '#64748b', fontStyle: 'italic' }}>Returned empty dataset.</p>
                              ) : (
                                <div className="data-table-container">
                                  <table className="data-table">
                                    <thead>
                                      <tr>
                                        {Object.keys(step.results[0] || {}).map((k, kIdx) => (
                                          <th key={kIdx}>{k}</th>
                                        ))}
                                      </tr>
                                    </thead>
                                    <tbody>
                                      {step.results.map((row, rIdx) => (
                                        <tr key={rIdx}>
                                          {Object.values(row).map((val, vIdx) => (
                                            <td key={vIdx}>
                                              {typeof val === 'object' && val !== null ? JSON.stringify(val) : String(val)}
                                            </td>
                                          ))}
                                        </tr>
                                      ))}
                                    </tbody>
                                  </table>
                                </div>
                              )
                            ) : (
                              <div style={{ display: 'flex', gap: '8px', fontSize: '0.95rem' }}>
                                <strong style={{ color: '#94a3b8' }}>Returned Value:</strong>
                                <code style={{ color: '#00f2fe', background: 'rgba(0,0,0,0.3)', padding: '2px 8px', borderRadius: '4px' }}>{String(step.results)}</code>
                              </div>
                            )}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            </>
          ) : (
            <div className="glass-card" style={{ borderLeft: '4px solid var(--color-critical)' }}>
              <h3 style={{ color: 'var(--color-critical)', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <AlertOctagon size={20} />
                <span>Query Planner Compilation Error</span>
              </h3>
              <ul style={{ paddingLeft: '20px', color: '#cbd5e1', fontSize: '0.95rem', marginTop: '12px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                {result.errors?.map((err, idx) => (
                  <li key={idx}>{err}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default SignalExplorer;
