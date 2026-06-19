import React, { useState } from 'react';
import { 
  Upload, 
  FileText, 
  Settings, 
  CheckCircle, 
  AlertTriangle 
} from 'lucide-react';
import { api } from '../utils/api';

function IngestCenter({ activeVehicleId }) {
  const [activeTab, setActiveTab] = useState('telemetry');
  
  // Telemetry Ingest State
  const [vehicleId, setVehicleId] = useState(activeVehicleId || '');
  const [telemetryFile, setTelemetryFile] = useState(null);
  const [telemetryLoading, setTelemetryLoading] = useState(false);
  const [telemetryResult, setTelemetryResult] = useState(null);
  const [telemetryError, setTelemetryError] = useState('');

  // DBC Ingest State
  const [dbcFile, setDbcFile] = useState(null);
  const [dbcLoading, setDbcLoading] = useState(false);
  const [dbcResult, setDbcResult] = useState(null);
  const [dbcError, setDbcError] = useState('');

  const handleTelemetrySubmit = async (e) => {
    e.preventDefault();
    if (!vehicleId.trim()) {
      setTelemetryError('A valid Vehicle ID is required to map telemetry records.');
      return;
    }
    if (!telemetryFile) {
      setTelemetryError('Please select a telemetry file first.');
      return;
    }

    setTelemetryLoading(true);
    setTelemetryError('');
    setTelemetryResult(null);

    const res = await api.uploadTelemetry(telemetryFile, vehicleId);
    setTelemetryLoading(false);

    if (res.success) {
      setTelemetryResult(res.data);
    } else {
      setTelemetryError(res.error || 'Failed to ingest telemetry logs.');
    }
  };

  const handleDbcSubmit = async (e) => {
    e.preventDefault();
    if (!dbcFile) {
      setDbcError('Please select a DBC file first.');
      return;
    }

    setDbcLoading(true);
    setDbcError('');
    setDbcResult(null);

    const res = await api.uploadDbc(dbcFile);
    setDbcLoading(false);

    if (res.success) {
      setDbcResult(res.data);
    } else {
      setDbcError(res.error || 'Failed to register DBC schema.');
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      {/* Header Banner */}
      <div className="header-banner" style={{ borderLeftColor: '#c084fc' }}>
        <h1 style={{ display: 'flex', alignItems: 'center', gap: '10px', margin: 0 }}>
          <span className="pulsing-dot" style={{ backgroundColor: '#c084fc' }}></span>
          <span>Data Ingestion & Ingest Center</span>
        </h1>
        <p style={{ margin: '5px 0 0 0', color: '#94a3b8' }}>
          Upload CAN DBC files for database indexing, and CAN telemetry logs for signal analysis.
        </p>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '12px', borderBottom: '1px solid var(--border-color)', marginBottom: '24px' }}>
        <button 
          className={`sidebar-btn ${activeTab === 'telemetry' ? 'active' : ''}`}
          style={{ width: 'auto', borderRadius: '8px 8px 0 0', borderLeft: 'none', borderBottom: activeTab === 'telemetry' ? '2px solid var(--color-primary)' : 'none', padding: '12px 24px' }}
          onClick={() => setActiveTab('telemetry')}
        >
          <span>📤 Upload Telemetry Log</span>
        </button>
        <button 
          className={`sidebar-btn ${activeTab === 'dbc' ? 'active' : ''}`}
          style={{ width: 'auto', borderRadius: '8px 8px 0 0', borderLeft: 'none', borderBottom: activeTab === 'dbc' ? '2px solid var(--color-primary)' : 'none', padding: '12px 24px' }}
          onClick={() => setActiveTab('dbc')}
        >
          <span>⚙️ Upload DBC Schema</span>
        </button>
      </div>

      {/* Tab Panels */}
      {activeTab === 'telemetry' ? (
        <div className="glass-card">
          <h3 style={{ marginBottom: '8px' }}>Ingest Raw Vehicle Telemetry</h3>
          <p style={{ color: '#94a3b8', marginBottom: '24px' }}>
            Supported formats: <strong>CSV, JSON, ASC (Vector Log), BLF (Binary Log), XLSX/XLS (Excel)</strong>.
          </p>

          {telemetryError && (
            <div className="badge badge-critical" style={{ width: '100%', padding: '12px 16px', borderRadius: '8px', marginBottom: '20px', display: 'flex', gap: '8px', textTransform: 'none' }}>
              <AlertTriangle size={16} />
              <span>{telemetryError}</span>
            </div>
          )}

          {telemetryResult && (
            <div className="badge badge-normal" style={{ width: '100%', padding: '12px 16px', borderRadius: '8px', marginBottom: '20px', display: 'flex', gap: '8px', textTransform: 'none' }}>
              <CheckCircle size={16} />
              <span>Telemetry logs processed and ingested successfully!</span>
            </div>
          )}

          <form onSubmit={handleTelemetrySubmit} style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
            <div className="form-group" style={{ maxWidth: '400px' }}>
              <label>Associated Vehicle ID (UUID)</label>
              <input 
                type="text" 
                className="input-control" 
                value={vehicleId} 
                onChange={(e) => setVehicleId(e.target.value)} 
                placeholder="UUID Associated with Log"
                required
                disabled={telemetryLoading}
              />
            </div>

            <div className="form-group">
              <label>Select Telemetry Log File</label>
              <div 
                className="dropzone"
                onClick={() => document.getElementById('telemetry-file-input').click()}
              >
                <Upload size={32} className="dropzone-icon" />
                {telemetryFile ? (
                  <div>
                    <strong style={{ color: 'var(--color-primary)' }}>{telemetryFile.name}</strong>
                    <div style={{ fontSize: '0.85rem', color: '#64748b', marginTop: '4px' }}>
                      {(telemetryFile.size / 1024).toFixed(1)} KB
                    </div>
                  </div>
                ) : (
                  <div>
                    <strong>Click to browse files</strong>
                    <div style={{ fontSize: '0.85rem', color: '#64748b', marginTop: '4px' }}>
                      CSV, JSON, ASC, BLF, XLSX, XLS
                    </div>
                  </div>
                )}
                <input 
                  id="telemetry-file-input"
                  type="file" 
                  style={{ display: 'none' }} 
                  accept=".csv,.json,.asc,.blf,.xlsx,.xls"
                  onChange={(e) => setTelemetryFile(e.target.files[0])}
                  disabled={telemetryLoading}
                />
              </div>
            </div>

            <button 
              type="submit" 
              className="btn btn-primary"
              disabled={telemetryLoading || !telemetryFile || !vehicleId}
              style={{ alignSelf: 'flex-start' }}
            >
              {telemetryLoading ? (
                <>
                  <span className="pulsing-dot"></span> Ingesting telemetry...
                </>
              ) : (
                <>
                  <Upload size={16} /> Process & Ingest Telemetry
                </>
              )}
            </button>
          </form>

          {telemetryResult && (
            <div style={{ marginTop: '24px', borderTop: '1px solid var(--border-color)', paddingTop: '20px' }}>
              <h4>Ingest Response Metadata</h4>
              <pre style={{ backgroundColor: 'rgba(0,0,0,0.3)', padding: '16px', borderRadius: '8px', fontFamily: 'monospace', fontSize: '0.85rem', overflowX: 'auto', marginTop: '8px', color: '#cbd5e1' }}>
                {JSON.stringify(telemetryResult, null, 2)}
              </pre>
            </div>
          )}
        </div>
      ) : (
        <div className="glass-card">
          <h3 style={{ marginBottom: '8px' }}>Ingest DBC Database File</h3>
          <p style={{ color: '#94a3b8', marginBottom: '24px' }}>
            Upload a CAN Database File (<code>.dbc</code>) to configure frame parsing and vector store signal maps.
          </p>

          {dbcError && (
            <div className="badge badge-critical" style={{ width: '100%', padding: '12px 16px', borderRadius: '8px', marginBottom: '20px', display: 'flex', gap: '8px', textTransform: 'none' }}>
              <AlertTriangle size={16} />
              <span>{dbcError}</span>
            </div>
          )}

          {dbcResult && (
            <div className="badge badge-normal" style={{ width: '100%', padding: '12px 16px', borderRadius: '8px', marginBottom: '20px', display: 'flex', gap: '8px', textTransform: 'none' }}>
              <CheckCircle size={16} />
              <span>DBC configuration file uploaded and registered successfully!</span>
            </div>
          )}

          <form onSubmit={handleDbcSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
            <div className="form-group">
              <label>Select DBC File</label>
              <div 
                className="dropzone"
                onClick={() => document.getElementById('dbc-file-input').click()}
              >
                <Settings size={32} className="dropzone-icon" />
                {dbcFile ? (
                  <div>
                    <strong style={{ color: 'var(--color-primary)' }}>{dbcFile.name}</strong>
                    <div style={{ fontSize: '0.85rem', color: '#64748b', marginTop: '4px' }}>
                      {(dbcFile.size / 1024).toFixed(1)} KB
                    </div>
                  </div>
                ) : (
                  <div>
                    <strong>Click to browse DBC file</strong>
                    <div style={{ fontSize: '0.85rem', color: '#64748b', marginTop: '4px' }}>
                      CAN database (.dbc) definition
                    </div>
                  </div>
                )}
                <input 
                  id="dbc-file-input"
                  type="file" 
                  style={{ display: 'none' }} 
                  accept=".dbc"
                  onChange={(e) => setDbcFile(e.target.files[0])}
                  disabled={dbcLoading}
                />
              </div>
            </div>

            <button 
              type="submit" 
              className="btn btn-primary"
              disabled={dbcLoading || !dbcFile}
              style={{ alignSelf: 'flex-start' }}
            >
              {dbcLoading ? (
                <>
                  <span className="pulsing-dot"></span> Ingesting DBC...
                </>
              ) : (
                <>
                  <Upload size={16} /> Process & Ingest DBC Schema
                </>
              )}
            </button>
          </form>

          {dbcResult && (
            <div style={{ marginTop: '24px', borderTop: '1px solid var(--border-color)', paddingTop: '20px' }}>
              <h4>Ingest Response Metadata</h4>
              <pre style={{ backgroundColor: 'rgba(0,0,0,0.3)', padding: '16px', borderRadius: '8px', fontFamily: 'monospace', fontSize: '0.85rem', overflowX: 'auto', marginTop: '8px', color: '#cbd5e1' }}>
                {JSON.stringify(dbcResult, null, 2)}
              </pre>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default IngestCenter;
