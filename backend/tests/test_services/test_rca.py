import pytest
from uuid import uuid4
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from app.agents.rca import RootCauseAnalysisAgent, get_stats
from app.models.signal import Signal
from app.models.fault_code import FaultCode
from app.models.rca_result import RCAResult


def test_get_stats_empty() -> None:
    """Tests get_stats helper with empty lists."""
    stats = get_stats([])
    assert stats["min"] == 0.0
    assert stats["max"] == 0.0
    assert stats["avg"] == 0.0
    assert stats["latest"] == 0.0
    assert stats["count"] == 0


def test_get_stats_values() -> None:
    """Tests get_stats helper with populated lists."""
    stats = get_stats([10.0, 20.0, 30.0])
    assert stats["min"] == 10.0
    assert stats["max"] == 30.0
    assert stats["avg"] == 20.0
    assert stats["latest"] == 10.0
    assert stats["count"] == 3


@pytest.mark.asyncio
async def test_rca_agent_evidence_collection_and_scoring() -> None:
    """Tests RootCauseAnalysisAgent evidence processing, anomaly warnings, and DB persistence."""
    vehicle_id = uuid4()
    fault_code_id = uuid4()
    
    # 1. Setup mock telemetry signals
    mock_signals = [
        MagicMock(spec=Signal, name="rpm", value=900.0, timestamp=datetime.now(timezone.utc)),
        MagicMock(spec=Signal, name="vehicle_speed", value=0.0, timestamp=datetime.now(timezone.utc)),
        MagicMock(spec=Signal, name="battery_voltage", value=11.2, timestamp=datetime.now(timezone.utc)),  # low voltage anomaly
        MagicMock(spec=Signal, name="coolant_temp", value=105.0, timestamp=datetime.now(timezone.utc)),    # overheating anomaly
    ]
    for idx, name in enumerate(["rpm", "vehicle_speed", "battery_voltage", "coolant_temp"]):
        mock_signals[idx].name = name

    # 2. Setup mock active fault code
    mock_fault = MagicMock(spec=FaultCode)
    mock_fault.id = fault_code_id
    mock_fault.code = "P0300"
    mock_fault.status = "active"

    # 3. Setup mock repositories
    mock_session = AsyncMock()
    
    # Mocking repositories return
    mock_signal_repo = AsyncMock()
    mock_signal_repo.get_by_vehicle.return_value = mock_signals
    
    mock_fault_repo = AsyncMock()
    mock_fault_repo.get_by_vehicle.return_value = [mock_fault]
    
    mock_rca_repo = AsyncMock()
    # Mock create method returning created record
    mock_created_rca = MagicMock(spec=RCAResult)
    mock_created_rca.id = uuid4()
    mock_rca_repo.create.return_value = mock_created_rca

    # Patch session instantiation to return these mock repositories
    async_session_ctx = MagicMock()
    async_session_ctx.return_value.__aenter__.return_value = mock_session

    # Setup ChatOllama structured output mock
    mock_rca_output = MagicMock()
    mock_rca_output.model_dump.return_value = {
        "root_cause": "Alternator failure causing battery voltage depletion under load.",
        "confidence_score": 0.9,
        "underlying_fault_codes": ["P0300"],
        "recommendations": ["Test alternator charging output", "Charge or replace battery"]
    }
    
    mock_llm_chain = AsyncMock()
    mock_llm_chain.ainvoke.return_value = mock_rca_output
    
    mock_ollama_instance = MagicMock()
    mock_ollama_instance.with_structured_output.return_value = mock_llm_chain

    # Apply patches and run RCA Agent
    with patch("app.agents.rca.AsyncSessionLocal", new=async_session_ctx), \
         patch("app.agents.rca.SignalRepository", return_value=mock_signal_repo), \
         patch("app.agents.rca.FaultCodeRepository", return_value=mock_fault_repo), \
         patch("app.agents.rca.RCAResultRepository", return_value=mock_rca_repo), \
         patch("app.agents.rca.ChatOllama", return_value=mock_ollama_instance):
             
        agent = RootCauseAnalysisAgent()
        state = {
            "vehicle_id": vehicle_id,
            "vin": "VIN_TEST_RCA",
            "fault_codes": ["P0300"],
            "diagnostic_report": {"summary": "Engine misfire detected."}
        }
        
        result = await agent.call(state)
        
        # Verify output state updates
        assert "rca_result" in result
        rca_res = result["rca_result"]
        assert rca_res["root_cause"] == "Alternator failure causing battery voltage depletion under load."
        assert rca_res["confidence_score"] == 0.9
        assert rca_res["id"] == str(mock_created_rca.id)
        
        # Verify repositories were called
        mock_signal_repo.get_by_vehicle.assert_called_once_with(vehicle_id, limit=500)
        mock_fault_repo.get_by_vehicle.assert_called_once_with(vehicle_id, active_only=True, limit=50)
        
        # Verify RCAResult record was persisted to DB
        mock_rca_repo.create.assert_called_once()
        create_arg = mock_rca_repo.create.call_args[0][0]
        assert create_arg["vehicle_id"] == vehicle_id
        assert create_arg["fault_code_id"] == fault_code_id
        assert create_arg["root_cause"] == rca_res["root_cause"]
        assert create_arg["confidence_score"] == 0.9
        assert create_arg["recommendations"] == rca_res["recommendations"]

        # Verify Ollama LLM was invoked with processed evidence
        mock_llm_chain.ainvoke.assert_called_once()
        messages_arg = mock_llm_chain.ainvoke.call_args[0][0]
        
        # messages_arg should contain HumanMessage with the analyzed warnings
        human_msg = messages_arg[1].content
        assert "P0300" in human_msg
        assert "Low battery voltage detected" in human_msg
        assert "Engine coolant overheating warning" in human_msg
