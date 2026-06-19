export class VehicleGPTAPI {
  constructor() {
    const protocol = window.location.protocol;
    const host = window.location.hostname;
    const port = window.location.port ? `:${window.location.port}` : '';
    this.baseUrl = `${protocol}//${host}${port}`;
    this.apiUrl = `${this.baseUrl}/api/v1`;
  }

  getHeaders(isMultipart = false) {
    const headers = {};
    if (!isMultipart) {
      headers['Content-Type'] = 'application/json';
    }
    const token = localStorage.getItem('token');
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }
    return headers;
  }

  async handleResponse(response) {
    if (!response.ok) {
      let errMsg = `HTTP Error ${response.status}`;
      try {
        const errData = await response.json();
        errMsg = errData.detail || errMsg;
      } catch (e) {
        // Fallback to text
        const text = await response.text().catch(() => "");
        if (text) errMsg = text.substring(0, 100);
      }
      throw new Error(errMsg);
    }
    return response.json();
  }

  async login(username, password) {
    try {
      const response = await fetch(`${this.apiUrl}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password }),
      });
      const data = await this.handleResponse(response);
      localStorage.setItem('token', data.access_token);
      localStorage.setItem('username', username);
      return { success: true, token: data.access_token, username };
    } catch (err) {
      return { success: false, error: err.message };
    }
  }

  async uploadDbc(file) {
    try {
      const formData = new FormData();
      formData.append('file', file);
      const response = await fetch(`${this.apiUrl}/upload/dbc`, {
        method: 'POST',
        headers: this.getHeaders(true),
        body: formData,
      });
      const data = await this.handleResponse(response);
      return { success: true, data };
    } catch (err) {
      return { success: false, error: err.message };
    }
  }

  async uploadTelemetry(file, vehicleId) {
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('vehicle_id', vehicleId);
      const response = await fetch(`${this.apiUrl}/upload/telemetry`, {
        method: 'POST',
        headers: this.getHeaders(true),
        body: formData,
      });
      const data = await this.handleResponse(response);
      return { success: true, data };
    } catch (err) {
      return { success: false, error: err.message };
    }
  }

  async runDiagnostics(vehicleId, faultCodes) {
    try {
      const response = await fetch(`${this.apiUrl}/process`, {
        method: 'POST',
        headers: this.getHeaders(),
        body: JSON.stringify({ vehicle_id: vehicleId, fault_codes: faultCodes }),
      });
      const data = await this.handleResponse(response);
      return { success: true, data };
    } catch (err) {
      return { success: false, error: err.message };
    }
  }

  async querySignals(question) {
    try {
      const response = await fetch(`${this.apiUrl}/query`, {
        method: 'POST',
        headers: this.getHeaders(),
        body: JSON.stringify({ question }),
      });
      const data = await this.handleResponse(response);
      return { success: true, data };
    } catch (err) {
      return { success: false, error: err.message };
    }
  }

  async ragChat(question) {
    try {
      const response = await fetch(`${this.apiUrl}/chat`, {
        method: 'POST',
        headers: this.getHeaders(),
        body: JSON.stringify({ question }),
      });
      const data = await this.handleResponse(response);
      return { success: true, data };
    } catch (err) {
      return { success: false, error: err.message };
    }
  }

  async getReports(vehicleId) {
    try {
      const response = await fetch(`${this.apiUrl}/report/${vehicleId}`, {
        method: 'GET',
        headers: this.getHeaders(),
      });
      const data = await this.handleResponse(response);
      return { success: true, data };
    } catch (err) {
      return { success: false, error: err.message };
    }
  }

  async generateInsights(dataset) {
    try {
      const response = await fetch(`${this.apiUrl}/report/insights`, {
        method: 'POST',
        headers: this.getHeaders(),
        body: JSON.stringify({ dataset }),
      });
      const data = await this.handleResponse(response);
      return { success: true, data };
    } catch (err) {
      return { success: false, error: err.message };
    }
  }
}

export const api = new VehicleGPTAPI();
