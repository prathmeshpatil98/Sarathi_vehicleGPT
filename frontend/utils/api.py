import os
import logging
from typing import Dict, Any, List, Optional
import httpx
import streamlit as st

logger = logging.getLogger(__name__)

class VehicleGPTAPI:
    """
    API client for calling the Sarathi VehicleGPT FastAPI backend.
    Interacts with JWT security, file uploads, diagnostics, queries, and insights.
    """
    def __init__(self):
        # Allow customization of backend URL via env variable or default to localhost:8000
        self.base_url = os.getenv("BACKEND_URL", "http://localhost:8000").rstrip("/")
        self.api_url = f"{self.base_url}/api/v1"
        self.timeout = 120.0  # Detailed LLM queries/workflows can take time

    def _get_headers(self) -> Dict[str, str]:
        """Assembles request headers including the authorization Bearer token if logged in."""
        headers = {}
        token = st.session_state.get("token")
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return headers

    def handle_exception(self, action: str, exc: Exception) -> Dict[str, Any]:
        """Provides a safe global error logger and dictionary return mapping."""
        logger.exception("Failed to execute action %s", action)
        error_msg = str(exc)
        if isinstance(exc, httpx.HTTPStatusError):
            try:
                # Attempt to extract detailed message returned by backend exception handler
                detail = exc.response.json().get("detail", error_msg)
                error_msg = f"{exc.response.status_code}: {detail}"
            except Exception:
                error_msg = f"HTTP Error {exc.response.status_code}: {exc.response.text}"
        elif isinstance(exc, httpx.TimeoutException):
            error_msg = f"Request timed out during operation '{action}'. Please try again."
        elif isinstance(exc, (httpx.ConnectError, httpx.ConnectTimeout)):
            error_msg = f"Could not connect to backend diagnostics server during '{action}'. Make sure the backend is active."
        return {"success": False, "error": error_msg}

    def login(self, username: str, password: str) -> Dict[str, Any]:
        """Authenticate with username and password, returning the JWT token."""
        url = f"{self.api_url}/auth/login"
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(url, json={"username": username, "password": password})
                response.raise_for_status()
                data = response.json()
                # Store credentials in session state
                st.session_state.token = data.get("access_token")
                st.session_state.username = username
                return {"success": True, "token": data.get("access_token")}
        except Exception as e:
            return self.handle_exception("Login", e)

    def upload_dbc(self, filename: str, file_bytes: bytes) -> Dict[str, Any]:
        """Upload a CAN DBC file to configure vector store parser schemas."""
        url = f"{self.api_url}/upload/dbc"
        try:
            files = {"file": (filename, file_bytes, "application/octet-stream")}
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(url, headers=self._get_headers(), files=files)
                response.raise_for_status()
                return {"success": True, "data": response.json()}
        except Exception as e:
            return self.handle_exception("Upload DBC", e)

    def upload_telemetry(self, filename: str, file_bytes: bytes, vehicle_id: str) -> Dict[str, Any]:
        """Upload telemetry data logs (CSV, JSON, ASC, BLF, Excel) for parsing and DB storage."""
        url = f"{self.api_url}/upload/telemetry"
        try:
            files = {"file": (filename, file_bytes, "application/octet-stream")}
            data = {"vehicle_id": vehicle_id}
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(url, headers=self._get_headers(), files=files, data=data)
                response.raise_for_status()
                return {"success": True, "data": response.json()}
        except Exception as e:
            return self.handle_exception("Upload Telemetry", e)

    def run_diagnostics(self, vehicle_id: str, fault_codes: List[str]) -> Dict[str, Any]:
        """Triggers the full multi-agent diagnostic process pipeline for a vehicle."""
        url = f"{self.api_url}/process"
        payload = {"vehicle_id": vehicle_id, "fault_codes": fault_codes}
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(url, headers=self._get_headers(), json=payload)
                response.raise_for_status()
                return {"success": True, "data": response.json()}
        except Exception as e:
            return self.handle_exception("Run Diagnostics", e)

    def query_signals(self, question: str) -> Dict[str, Any]:
        """Ask a natural language query against the SQL telemetry database using NL-to-SQL planner/executor."""
        url = f"{self.api_url}/query"
        payload = {"question": question}
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(url, headers=self._get_headers(), json=payload)
                response.raise_for_status()
                return {"success": True, "data": response.json()}
        except Exception as e:
            return self.handle_exception("Query Signals", e)

    def rag_chat(self, question: str) -> Dict[str, Any]:
        """Submit a query to the vector RAG subsystem for technical specifications answers."""
        url = f"{self.api_url}/chat"
        payload = {"question": question}
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(url, headers=self._get_headers(), json=payload)
                response.raise_for_status()
                return {"success": True, "data": response.json()}
        except Exception as e:
            return self.handle_exception("RAG Chat", e)

    def get_reports(self, vehicle_id: str) -> Dict[str, Any]:
        """Fetch all reports stored in the database for a target vehicle."""
        url = f"{self.api_url}/report/{vehicle_id}"
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.get(url, headers=self._get_headers())
                response.raise_for_status()
                return {"success": True, "data": response.json()}
        except Exception as e:
            return self.handle_exception("Get Reports", e)

    def generate_insights(self, dataset: Dict[str, Any]) -> Dict[str, Any]:
        """Trigger the Vehicle Insights Agent directly to summarize a dataset."""
        url = f"{self.api_url}/report/insights"
        payload = {"dataset": dataset}
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(url, headers=self._get_headers(), json=payload)
                response.raise_for_status()
                return {"success": True, "data": response.json()}
        except Exception as e:
            return self.handle_exception("Generate Insights", e)
