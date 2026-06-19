import pytest
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock, patch

from app.agents.validator import QueryValidationAgent
from app.agents.chart import ChartGenerationAgent, ChartGenerationSchema
from app.agents.health import VehicleHealthAgent, VehicleHealthSchema
from app.agents.rag_agent import RAGAgent
from app.agents.planner import QueryPlan, QueryStep, FilterCondition, PlannerValidationError


# --- 1. QueryValidationAgent Tests ---

def test_query_validation_agent_valid_plan() -> None:
    """Verifies QueryValidationAgent accepts a valid query plan."""
    agent = QueryValidationAgent()
    plan = QueryPlan(
        original_question="Show signals for vehicle X",
        steps=[
            QueryStep(
                entity="signals",
                operation="fetch",
                filters=[
                    FilterCondition(field="vehicle_id", operator="eq", value="some-uuid")
                ],
                limit=100
            )
        ],
        explanation="Fetches telemetry signals for the vehicle."
    )
    
    # Should not raise exception
    agent.validate_plan(plan)


def test_query_validation_agent_sql_injection() -> None:
    """Asserts that malicious filter inputs trigger a validation error."""
    agent = QueryValidationAgent()
    plan = QueryPlan(
        original_question="Hack database",
        steps=[
            QueryStep(
                entity="vehicles",
                operation="fetch",
                filters=[
                    FilterCondition(field="vin", operator="eq", value="' UNION SELECT * FROM users --")
                ],
                limit=100
            )
        ],
        explanation="Attempts SQL injection."
    )
    
    with pytest.raises(PlannerValidationError) as exc_info:
        agent.validate_plan(plan)
    assert "SQL Injection" in str(exc_info.value)


# --- 2. ChartGenerationAgent Tests ---

@pytest.mark.asyncio
async def test_chart_generation_agent_python_stats() -> None:
    """Checks programmatic stat calculations for KPIs and anomalies."""
    agent = ChartGenerationAgent()
    
    rows = [
        {"timestamp": "2026-06-19T10:00:00", "value": 5000.0, "name": "engine_rpm"},
        {"timestamp": "2026-06-19T10:01:00", "value": 2000.0, "name": "engine_rpm"},
        {"timestamp": "2026-06-19T10:02:00", "value": 3500.0, "name": "engine_rpm"},
    ]
    
    # Internal stats calculation check
    stats = agent._calculate_python_stats(rows)
    kpis = stats["kpis"]
    anomalies = stats["anomalies"]
    
    assert len(kpis) > 0
    # Average RPM = (5000 + 2000 + 3500) / 3 = 3500
    assert any(k.metric == "Average Engine Rpm" and k.value == "3500.00" for k in kpis)
    assert any(k.metric == "Maximum Engine Rpm" and k.value == "5000.00" for k in kpis)
    # RPM > 4500 should trigger an anomaly
    assert len(anomalies) == 1
    assert anomalies[0].signal == "engine_rpm"
    assert anomalies[0].value == 5000.0
    assert "exceeded" in anomalies[0].reason


@pytest.mark.asyncio
async def test_chart_generation_agent_llm_call() -> None:
    """Tests ChartGenerationAgent LLM spec compilation and schema generation."""
    agent = ChartGenerationAgent()
    rows = [{"timestamp": "2026-06-19T10:00:00", "value": 2400.0, "name": "engine_rpm"}]
    
    mock_spec_dict = {
        "visualization_type": "line_chart",
        "chart_configuration": {
            "x_column": "timestamp",
            "y_columns": ["value"],
            "title": "Engine RPM Over Time"
        },
        "kpis": [],
        "insights": ["RPM remains within range."],
        "anomalies": [],
        "recommendations": ["No remediation action required."]
    }
    
    mock_chain = AsyncMock()
    mock_chain.ainvoke.return_value = mock_spec_dict
    
    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value = mock_chain
    
    with patch("app.agents.chart.ChatOllama", return_value=mock_llm):
        spec = await agent.generate_spec(rows, intent="engine_performance")
        assert isinstance(spec, ChartGenerationSchema)
        assert spec.visualization_type == "line_chart"
        assert spec.chart_configuration["x_column"] == "timestamp"
        assert "RPM remains within range." in spec.insights


# --- 3. VehicleHealthAgent Tests ---

def test_vehicle_health_agent_scoring() -> None:
    """Verifies that subsystem health scores are computed deterministically."""
    agent = VehicleHealthAgent()
    
    telemetry = [
        {"name": "coolant_temperature", "value": 110.0},  # high temp -> Engine penalty
        {"name": "battery_voltage", "value": 11.0},        # low voltage -> Battery penalty
    ]
    dtcs = ["P0300", "P0562"]  # Engine misfire, Battery charging low
    
    scores = agent.compute_health_scores(telemetry, dtcs)
    
    # Engine score starts at 100
    # Coolant overheating: -15
    # P0300 DTC: -20
    # Expected: 65.0
    assert scores["engine_score"] == 65.0
    
    # Battery score starts at 100
    # Battery low voltage: -20
    # P0562 DTC: -25
    # Expected: 55.0
    assert scores["battery_score"] == 55.0
    
    # Overall score is min of all subsystems (55.0)
    assert scores["overall_score"] == 55.0
    assert scores["subsystems"]["engine"].status == "Warning"
    assert scores["subsystems"]["battery"].status == "Warning"


@pytest.mark.asyncio
async def test_vehicle_health_agent_llm_call() -> None:
    """Tests VehicleHealthAgent LLM diagnostics aggregation execution."""
    agent = VehicleHealthAgent()
    telemetry = [{"name": "coolant_temperature", "value": 90.0}]
    dtcs = []
    
    mock_health_dict = {
        "overall_score": 100.0,
        "subsystems": {},
        "summary": "Vehicle is healthy.",
        "recommendations": ["Perform standard maintenance."]
    }
    
    mock_chain = AsyncMock()
    mock_chain.ainvoke.return_value = mock_health_dict
    
    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value = mock_chain
    
    with patch("app.agents.health.ChatOllama", return_value=mock_llm):
        report = await agent.analyze_health(telemetry, dtcs)
        assert isinstance(report, VehicleHealthSchema)
        assert report.overall_score == 100.0
        assert report.summary == "Vehicle is healthy."


# --- 4. RAGAgent Tests ---

@pytest.mark.asyncio
async def test_rag_agent_query() -> None:
    """Tests RAGAgent technical manuals Q&A lookup."""
    agent = RAGAgent()
    question = "How to clear DTC P0300?"
    
    mock_rag_response = MagicMock()
    mock_rag_response.answer = "Refer to DTC troubleshooting page 42 [1]."
    mock_citation = MagicMock()
    mock_citation.id = 1
    mock_citation.filename = "obd_manual.pdf"
    mock_rag_response.citations = [mock_citation]
    
    # Mock both vector store initialization and retrieval service
    mock_vector_store = MagicMock()
    
    with patch("app.agents.rag_agent.init_qdrant_vector_store", return_value=mock_vector_store):
        with patch("app.agents.rag_agent.RAGService") as mock_service_class:
            mock_service_instance = AsyncMock()
            mock_service_instance.query.return_value = mock_rag_response
            mock_service_class.return_value = mock_service_instance
            
            res = await agent.answer_question(question)
            
            assert res.answer == "Refer to DTC troubleshooting page 42 [1]."
            assert len(res.citations) == 1
            assert res.citations[0].filename == "obd_manual.pdf"
            mock_service_instance.query.assert_called_once_with(question=question, filters=None, k=4)
