import React, { useState } from 'react';
import { 
  ShieldAlert, 
  CheckSquare, 
  Wrench, 
  HelpCircle,
  Clock,
  BatteryCharging,
  Gauge
} from 'lucide-react';

function RCAIsolation({ activeVehicleId, lastRcaResult }) {
  const [checkedSteps, setCheckedSteps] = useState({});

  const handleCheckboxChange = (idx) => {
    setCheckedSteps(prev => ({
      ...prev,
      [idx]: !prev[idx]
    }));
  };

  if (!lastRcaResult) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
        {/* Header */}
        <div className="header-banner" style={{ borderLeftColor: '#f59e0b' }}>
          <h1 style={{ display: 'flex', alignItems: 'center', gap: '10px', margin: 0 }}>
            <span className="pulsing-dot" style={{ backgroundColor: '#f59e0b' }}></span>
            <span>Root Cause Isolation & Analysis</span>
          </h1>
          <p style={{ margin: '5px 0 0 0', color: '#94a3b8' }}>
            Detailed fault diagnostic isolation, statistical telemetry evidence, and confidence score rankings.
          </p>
        </div>

        <div className="glass-card" style={{ textAlign: 'center', padding: '80px 20px', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '16px' }}>
          <ShieldAlert size={48} color="#f59e0b" />
          <h3 style={{ color: '#cbd5e1', margin: 0 }}>No Active RCA Results Found</h3>
          <p style={{ color: '#64748b', maxWidth: '480px', margin: 0, fontSize: '0.95rem', lineHeight: '1.5' }}>
            Root Cause Analysis requires telemetry context. Please visit the <strong>Dashboard</strong> to select a vehicle ID and trigger a diagnostic workflow check first.
          </p>
        </div>
      </div>
    );
  }

  const confVal = parseFloat(lastRcaResult.confidence_score || 0.0);
  const confPct = Math.round(confVal * 100);
  
  let confColor = '#ef4444';
  let rating = 'LOW CERTAINTY';
  if (confVal > 0.8) {
    confColor = '#10b981';
    rating = 'HIGH CERTAINTY';
  } else if (confVal > 0.5) {
    confColor = '#f59e0b';
    rating = 'MODERATE CERTAINTY';
  }

  const underlyingCodes = lastRcaResult.underlying_fault_codes || ['N/A'];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      {/* Header */}
      <div className="header-banner" style={{ borderLeftColor: '#f59e0b' }}>
        <h1 style={{ display: 'flex', alignItems: 'center', gap: '10px', margin: 0 }}>
          <span className="pulsing-dot" style={{ backgroundColor: '#f59e0b' }}></span>
          <span>Root Cause Isolation & Analysis</span>
        </h1>
        <p style={{ margin: '5px 0 0 0', color: '#94a3b8' }}>
          Detailed fault diagnostic isolation, statistical telemetry evidence, and confidence score rankings.
        </p>
      </div>

      {/* Context Badge */}
      <div style={{ backgroundColor: 'rgba(245, 158, 11, 0.08)', border: '1px solid rgba(245, 158, 11, 0.2)', borderRadius: '12px', padding: '16px', marginBottom: '24px', fontSize: '0.95rem', color: '#cbd5e1', display: 'flex', flexWrap: 'wrap', gap: '16px' }}>
        <span>📋 <strong>Active Evaluation Context:</strong></span>
        <span>• <strong>Vehicle ID:</strong> <code style={{ color: '#00f2fe' }}>{activeVehicleId}</code></span>
        <span>• <strong>Primary Codes:</strong> <code style={{ color: '#00f2fe' }}>{underlyingCodes.join(', ')}</code></span>
      </div>

      {/* Two Column details */}
      <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '24px', flexGrow: 1 }}>
        {/* Left Column */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* Isolated Failure card */}
          <div className="glass-card">
            <h3 style={{ color: '#f59e0b', marginBottom: '12px' }}>Isolated Failure Cause</h3>
            <p style={{ color: '#cbd5e1', fontSize: '1.1rem', lineHeight: '1.6', margin: 0 }}>
              {lastRcaResult.root_cause}
            </p>
          </div>

          {/* Action Plan Checklist card */}
          <div className="glass-card">
            <h3 style={{ color: '#00f2fe', marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <CheckSquare size={20} />
              <span>Actionable Repair & Remediation Plan</span>
            </h3>
            <p style={{ color: '#94a3b8', fontSize: '0.9rem', marginBottom: '20px' }}>
              Execute the following recommendations sequentially on the shop floor:
            </p>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              {lastRcaResult.recommendations?.length > 0 ? (
                lastRcaResult.recommendations.map((rec, idx) => {
                  const isChecked = !!checkedSteps[idx];
                  return (
                    <div 
                      key={idx} 
                      style={{ 
                        display: 'flex', 
                        alignItems: 'flex-start', 
                        gap: '12px',
                        padding: '12px 16px',
                        background: isChecked ? 'rgba(16, 185, 129, 0.04)' : 'rgba(255, 255, 255, 0.02)',
                        border: isChecked ? '1px solid rgba(16, 185, 129, 0.15)' : '1px solid var(--border-color)',
                        borderRadius: '8px',
                        transition: 'all 0.2s',
                        cursor: 'pointer'
                      }}
                      onClick={() => handleCheckboxChange(idx)}
                    >
                      <input 
                        type="checkbox" 
                        checked={isChecked}
                        onChange={() => {}} // Controlled via container click
                        style={{ marginTop: '3px', cursor: 'pointer' }}
                      />
                      <div style={{ fontSize: '0.95rem', color: isChecked ? '#94a3b8' : '#f8fafc', textDecoration: isChecked ? 'line-through' : 'none' }}>
                        <strong>Step {idx + 1}:</strong> {rec}
                      </div>
                    </div>
                  );
                })
              ) : (
                <p style={{ color: '#64748b', fontStyle: 'italic' }}>*No repair steps generated for this fault.*</p>
              )}
            </div>
          </div>
        </div>

        {/* Right Column */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* Confidence Dial Card */}
          <div className="glass-card" style={{ textAlign: 'center', display: 'flex', flexDirection: 'column', alignItems: 'center', padding: '30px 20px' }}>
            <h4 style={{ color: '#cbd5e1', marginBottom: '16px' }}>Confidence Rating</h4>
            
            <div style={{ fontSize: '3.6rem', fontWeight: 800, fontFamily: "'Outfit'", color: confColor, lineHeight: 1 }}>
              {confPct}%
            </div>
            <div style={{ fontSize: '0.8rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.1em', color: '#94a3b8', marginTop: '6px', marginBottom: '20px' }}>
              {rating}
            </div>

            {/* Custom progress bar */}
            <div style={{ width: '100%', height: '6px', backgroundColor: 'rgba(255,255,255,0.08)', borderRadius: '10px', overflow: 'hidden' }}>
              <div style={{ width: `${confPct}%`, height: '100%', backgroundColor: confColor, transition: 'width 0.5s ease' }}></div>
            </div>
            
            <span style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '12px', lineHeight: '1.4' }}>
              AI verification index mapping based on telemetry warning signs and historical misfires.
            </span>
          </div>

          {/* Evaluated Signals list */}
          <div className="glass-card">
            <h4 style={{ color: '#cbd5e1', marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Clock size={16} color="#64748b" />
              <span>Evaluated Signals</span>
            </h4>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', fontSize: '0.9rem', color: '#cbd5e1' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Gauge size={14} color="#00f2fe" />
                <span>Engine speed (RPM)</span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Gauge size={14} color="#00f2fe" />
                <span>Vehicle travel speed (km/h)</span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <BatteryCharging size={14} color="#00f2fe" />
                <span>Battery charge state (V)</span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Clock size={14} color="#00f2fe" />
                <span>Coolant temperature (°C)</span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <CheckSquare size={14} color="#00f2fe" />
                <span>Brake pedal activation state</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default RCAIsolation;
