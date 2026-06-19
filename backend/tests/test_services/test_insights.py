import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.agents.insights import (
    VehicleInsightsAgent,
    VehicleInsightsSchema,
    KeyFinding,
    RiskIndicator,
)
from app.agents.state import AgentState


@pytest.mark.asyncio
async def test_insights_agent_analyze_dataset() -> None:
    """Tests the VehicleInsightsAgent.analyze_dataset directly with a structured JSON dataset."""
    dataset = {
        "vin": "VIN_INSIGHTS_123",
        "fault_codes": ["P0300"],
        "telemetry_summary": {
            "battery_voltage": {"min": 11.0, "max": 11.5, "avg": 11.2},
            "coolant_temp": {"min": 90.0, "max": 105.0, "avg": 95.0}
        }
    }

    # Setup ChatOllama mocks returning a structured dict
    mock_output_dict = {
        "executive_summary": "Test executive summary.",
        "key_findings": [
            {
                "parameter": "battery_voltage",
                "observation": "Battery voltage is low.",
                "evidence": "Average voltage is 11.2V"
            }
        ],
        "risk_indicators": [
            {
                "severity": "High",
                "description": "Low voltage risk.",
                "trigger_data": "11.2V"
            }
        ],
        "recommendations": ["Recharge or replace battery."]
    }

    mock_llm_chain = AsyncMock()
    mock_llm_chain.ainvoke.return_value = mock_output_dict

    mock_ollama_instance = MagicMock()
    mock_ollama_instance.with_structured_output.return_value = mock_llm_chain

    with patch("app.agents.insights.ChatOllama", return_value=mock_ollama_instance):
        agent = VehicleInsightsAgent()
        insights = await agent.analyze_dataset(dataset)

        assert isinstance(insights, VehicleInsightsSchema)
        assert insights.executive_summary == "Test executive summary."
        assert len(insights.key_findings) == 1
        assert insights.key_findings[0].parameter == "battery_voltage"
        assert insights.key_findings[0].evidence == "Average voltage is 11.2V"
        assert insights.risk_indicators[0].severity == "High"

        # Verify LLM call arguments and anti-hallucination constraint instructions
        mock_llm_chain.ainvoke.assert_called_once()
        messages = mock_llm_chain.ainvoke.call_args[0][0]
        
        system_content = messages[0].content
        assert "STRICT RULES" in system_content
        assert "MUST NOT hallucinate" in system_content
        
        human_content = messages[1].content
        assert "VIN_INSIGHTS_123" in human_content
        assert "P0300" in human_content


@pytest.mark.asyncio
async def test_insights_agent_langgraph_node_call() -> None:
    """Tests the VehicleInsightsAgent.call method within the LangGraph node context."""
    state = {
        "vehicle_id": None,
        "vin": "VIN_STATE_123",
        "fault_codes": ["P0300", "P0171"],
        "telemetry_summary": {
            "rpm": {"min": 800, "max": 3000, "avg": 1500}
        },
        "errors": [],
        "current_step": "retrieve_telemetry"
    }

    # Setup ChatOllama mocks returning a structured dict
    mock_output_dict = {
        "executive_summary": "State summary.",
        "key_findings": [],
        "risk_indicators": [],
        "recommendations": []
    }

    mock_llm_chain = AsyncMock()
    mock_llm_chain.ainvoke.return_value = mock_output_dict

    mock_ollama_instance = MagicMock()
    mock_ollama_instance.with_structured_output.return_value = mock_llm_chain

    with patch("app.agents.insights.ChatOllama", return_value=mock_ollama_instance):
        agent = VehicleInsightsAgent()
        result = await agent.call(state)

        assert "vehicle_insights" in result
        assert result["current_step"] == "insights"
        assert result["vehicle_insights"]["executive_summary"] == "State summary."
