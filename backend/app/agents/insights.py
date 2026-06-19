import os
import json
import logging
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_ollama import ChatOllama

from app.agents.contracts import AgentContract
from app.agents.state import AgentState

logger = logging.getLogger(__name__)

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3:8b")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")


class KeyFinding(BaseModel):
    """
    Structured key diagnostic finding supported directly by telemetry data.
    """
    parameter: str = Field(description="The telemetry parameter analyzed (e.g. Engine Speed, Coolant Temp).")
    observation: str = Field(description="Detailed observation from the dataset.")
    evidence: str = Field(description="Exact data metric or value from the dataset supporting this observation.")


class RiskIndicator(BaseModel):
    """
    Structured risk indicator flagging anomalies or potential vehicle failures.
    """
    severity: str = Field(description="Risk severity level: Low, Medium, High, Critical.")
    description: str = Field(description="Detailed explanation of the risk.")
    trigger_data: str = Field(description="The exact telemetry reading or DTC triggering this risk.")


class VehicleInsightsSchema(BaseModel):
    """
    Structured response representing the generated vehicle insights.
    """
    executive_summary: str = Field(description="Concise diagnostic executive summary of the vehicle.")
    key_findings: List[KeyFinding] = Field(description="List of observations backed by telemetry data.")
    risk_indicators: List[RiskIndicator] = Field(description="List of risk points and anomalies.")
    recommendations: List[str] = Field(description="Actionable repair steps derived from the insights.")


# Prompts enforcing strict anti-hallucination rules
INSIGHTS_SYSTEM_PROMPT = """
You are an expert automotive telemetry analyst.
Your job is to analyze the provided structured JSON dataset containing vehicle metrics and diagnostics, and generate structured vehicle insights.

**STRICT RULES**:
1. You MUST ONLY use the actual data, values, parameters, and fault codes present in the provided JSON dataset.
2. You MUST NOT hallucinate, assume, or extrapolate any values, units, warnings, or fault codes that are not explicitly defined in the dataset.
3. Every finding or risk trigger MUST directly reference actual parameters and values from the dataset.

You MUST return a structured JSON response matching the VehicleInsightsSchema.
"""

INSIGHTS_USER_PROMPT = "Structured JSON Dataset:\n{dataset_json}\n\nAnalyze and generate the vehicle insights JSON."


class VehicleInsightsAgent(AgentContract):
    """
    Vehicle Insights Agent that processes structured JSON datasets,
    enforces strict factual check constraints, and generates key diagnostic findings.
    """

    @property
    def name(self) -> str:
        return "insights_agent"

    async def analyze_dataset(self, dataset: Dict[str, Any]) -> VehicleInsightsSchema:
        """
        Analyzes any structured JSON dataset and returns validated VehicleInsightsSchema.
        """
        if not dataset:
            raise ValueError("Dataset cannot be empty.")

        dataset_json = json.dumps(dataset, indent=2)

        try:
            llm = ChatOllama(
                model=OLLAMA_MODEL,
                base_url=OLLAMA_BASE_URL,
                temperature=0.0
            )
            structured_llm = llm.with_structured_output(VehicleInsightsSchema)

            logger.info("Executing VehicleInsightsAgent LLM analysis")
            output = await structured_llm.ainvoke([
                SystemMessage(content=INSIGHTS_SYSTEM_PROMPT),
                HumanMessage(content=INSIGHTS_USER_PROMPT.format(dataset_json=dataset_json))
            ])

            if isinstance(output, dict):
                return VehicleInsightsSchema(**output)
            return output

        except Exception as e:
            logger.error("Failed to execute vehicle insights analysis: %s", str(e))
            raise RuntimeError(f"Insights analysis execution failed: {str(e)}") from e

    async def call(self, state: AgentState) -> Dict[str, Any]:
        """
        Integrates with the LangGraph state flow, extracting telemetry and DTCs,
        generating insights, and updating the state context.
        """
        logger.info("LangGraph Node: insights")

        # Gather dataset from state
        dataset = {
            "vin": state.get("vin"),
            "fault_codes": state.get("fault_codes", []),
            "telemetry_summary": state.get("telemetry_summary", {})
        }

        try:
            insights = await self.analyze_dataset(dataset)
            insights_dict = insights.model_dump() if hasattr(insights, "model_dump") else insights
            
            return {
                "vehicle_insights": insights_dict,
                "current_step": "insights"
            }
        except Exception as e:
            logger.error("Error in insights node: %s", str(e))
            return {
                "errors": [f"Insights generation LLM error: {str(e)}"],
                "current_step": "insights"
            }
