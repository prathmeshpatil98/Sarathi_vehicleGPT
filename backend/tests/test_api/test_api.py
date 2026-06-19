import pytest
from datetime import datetime, timezone
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient

from app.main import app
from app.auth.security import create_access_token, get_password_hash

client = TestClient(app)


def test_health_check() -> None:
    """Tests the root health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "sarathi-vehiclegpt-backend"


def test_auth_login_success() -> None:
    """Tests login endpoint with correct credentials."""
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "technician", "password": "sarathi2026"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_auth_login_invalid() -> None:
    """Tests login endpoint with incorrect credentials."""
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "technician", "password": "wrong_password"}
    )
    assert response.status_code == 401


def test_secured_endpoints_require_token() -> None:
    """Verifies that all diagnostics and operations endpoints reject unauthorized access."""
    # Test upload
    response = client.post("/api/v1/upload/dbc")
    assert response.status_code == 401
    
    # Test process
    response = client.post("/api/v1/process", json={"vehicle_id": str(uuid4())})
    assert response.status_code == 401

    # Test query
    response = client.post("/api/v1/query", json={"question": "What is speed?"})
    assert response.status_code == 401

    # Test chat
    response = client.post("/api/v1/chat", json={"question": "What is misfire?"})
    assert response.status_code == 401

    # Test report
    response = client.get(f"/api/v1/report/{uuid4()}")
    assert response.status_code == 401


@patch("app.api.v1.endpoints.upload.IngestionService")
def test_upload_dbc_success(mock_ingestion_cls: MagicMock) -> None:
    """Tests the upload DBC endpoint when authorized."""
    token = create_access_token({"sub": "technician"})
    headers = {"Authorization": f"Bearer {token}"}

    # Mock ingestion service return
    mock_service = MagicMock()
    mock_service.ingest_dbc = AsyncMock(return_value={
        "upload_id": str(uuid4()),
        "status": "completed",
        "total_signals": 10
    })
    mock_ingestion_cls.return_value = mock_service

    # Upload files
    files = {"file": ("test.dbc", b"BO_ 200 TestNode: 8 Vector__XXX", "application/octet-stream")}
    response = client.post("/api/v1/upload/dbc", headers=headers, files=files)
    
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "completed"
    assert data["total_signals"] == 10


@patch("app.api.v1.endpoints.process.diagnostic_graph")
def test_process_diagnostics_success(mock_graph: MagicMock) -> None:
    """Tests the process diagnostics workflow endpoint when authorized."""
    token = create_access_token({"sub": "technician"})
    headers = {"Authorization": f"Bearer {token}"}
    
    vehicle_id = uuid4()
    
    # Mock LangGraph return state
    mock_graph.ainvoke = AsyncMock(return_value={
        "vin": "VIN_MOCK_123",
        "diagnostic_report": {
            "title": "MOCK HEALTH REPORT",
            "summary": "Vehicle is healthy.",
            "critical_issues": [],
            "system_status": {},
            "severity_level": "Low"
        },
        "rca_result": None,
        "errors": []
    })

    payload = {
        "vehicle_id": str(vehicle_id),
        "fault_codes": ["P0300"]
    }
    response = client.post("/api/v1/process", headers=headers, json=payload)
    
    assert response.status_code == 200
    data = response.json()
    assert data["vehicle_id"] == str(vehicle_id)
    assert data["vin"] == "VIN_MOCK_123"
    assert data["diagnostic_report"]["title"] == "MOCK HEALTH REPORT"
    assert data["rca_result"] is None


@patch("app.api.v1.endpoints.query.QueryPlannerService")
@patch("app.api.v1.endpoints.query.QueryExecutionService")
def test_execute_query_pipeline_success(mock_executor_cls: MagicMock, mock_planner_cls: MagicMock) -> None:
    """Tests the natural language database query pipeline when authorized."""
    token = create_access_token({"sub": "technician"})
    headers = {"Authorization": f"Bearer {token}"}

    # Mock planner and executor
    from app.agents import QueryPlan, QueryStep
    mock_step = QueryStep(
        entity="signals",
        operation="fetch",
        filters=[]
    )
    mock_plan = QueryPlan(
        original_question="What is the battery voltage?",
        steps=[mock_step],
        explanation="Executed count step."
    )
    mock_planner = MagicMock()
    mock_planner.plan = AsyncMock(return_value=mock_plan)
    mock_planner_cls.return_value = mock_planner

    mock_executor = MagicMock()
    mock_executor.execute = AsyncMock(return_value={
        "original_question": "What is the battery voltage?",
        "success": True,
        "step_results": [],
        "execution_explanation": "Executed count step."
    })
    mock_executor_cls.return_value = mock_executor

    payload = {"question": "What is the battery voltage?"}
    response = client.post("/api/v1/query", headers=headers, json=payload)
    
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["query_result"]["execution_explanation"] == "Executed count step."


@patch("app.api.v1.endpoints.chat.init_qdrant_vector_store")
@patch("app.api.v1.endpoints.chat.RAGService")
def test_chat_knowledge_base_success(mock_rag_service_cls: MagicMock, mock_init_store: MagicMock) -> None:
    """Tests the RAG cited chat Q&A endpoint when authorized."""
    token = create_access_token({"sub": "technician"})
    headers = {"Authorization": f"Bearer {token}"}

    # Mock RAG Service return
    mock_service = MagicMock()
    mock_service.query = AsyncMock(return_value={
        "answer": "Refer to the coolant specs [1].",
        "citations": [
            {
                "id": 1,
                "source_type": "service_manual",
                "filename": "tesla_specs.txt",
                "snippet": "coolant is...",
                "page_number": 12
            }
        ]
    })
    mock_rag_service_cls.return_value = mock_service

    payload = {"question": "Coolant specs?"}
    response = client.post("/api/v1/chat", headers=headers, json=payload)
    
    assert response.status_code == 200
    data = response.json()
    assert "coolant specs [1]" in data["answer"]
    assert len(data["citations"]) == 1
    assert data["citations"][0]["filename"] == "tesla_specs.txt"


@patch("app.api.v1.endpoints.report.ReportRepository")
def test_get_vehicle_reports_success(mock_repo_cls: MagicMock) -> None:
    """Tests report retrieval route when authorized."""
    token = create_access_token({"sub": "technician"})
    headers = {"Authorization": f"Bearer {token}"}
    
    vehicle_id = uuid4()
    
    # Mock report rows
    mock_report = MagicMock()
    mock_report.id = uuid4()
    mock_report.vehicle_id = vehicle_id
    mock_report.title = "DIAG REPORT"
    mock_report.summary = "summary text"
    mock_report.content = {"info": "detailed"}
    mock_report.created_at = datetime.now(timezone.utc)

    mock_repo = MagicMock()
    mock_repo.get_by_vehicle = AsyncMock(return_value=[mock_report])
    mock_repo_cls.return_value = mock_repo

    response = client.get(f"/api/v1/report/{vehicle_id}", headers=headers)
    
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["title"] == "DIAG REPORT"
    assert data[0]["vehicle_id"] == str(vehicle_id)
