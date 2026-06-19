import os
import logging
from typing import Dict, List, Any
from pydantic import BaseModel, Field
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_ollama import ChatOllama

from app.agents.contracts import AgentContract
from app.agents.state import AgentState

logger = logging.getLogger(__name__)

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3:8b")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")


class SubsystemHealth(BaseModel):
    """
    Diagnostic score and issues list for a single vehicle subsystem.
    """
    status: str = Field(description="Subsystem status: Excellent, Good, Warning, Critical.")
    score: float = Field(description="Health score index from 0.0 to 100.0.")
    anomalies_count: int = Field(description="Number of anomalies flagged.")
    issues: List[str] = Field(default_factory=list, description="Subsystem issues and explanations.")


class VehicleHealthSchema(BaseModel):
    """
    Overall vehicle diagnostic health scoring structure.
    """
    overall_score: float = Field(description="Overall consolidated vehicle health score (0-100).")
    subsystems: Dict[str, SubsystemHealth] = Field(description="Subsystem health maps.")
    summary: str = Field(description="Technician executive diagnostics summary description.")
    recommendations: List[str] = Field(default_factory=list, description="remendations list.")


HEALTH_SYSTEM_PROMPT = """
You are an expert Automotive Diagnostic Systems Engineer.
Review the programmatically calculated vehicle health scores and active DTC fault codes, and compose an executive technician diagnostics summary and recommendations.

**STRICT RULES**:
1. Do NOT modify the health scores, statuses, or DTC fault codes. Only interpret and summarize them.
2. Provide engineering-grade explanations for the ratings.

You MUST return a structured JSON response matching VehicleHealthSchema.
"""

HEALTH_USER_PROMPT = """
Active DTC Codes: {dtcs}
Telemetry Analysis & Calculated Scores:
- Engine Health: {engine_score}/100 (Anomalies: {engine_anom}, Issues: {engine_issues})
- Battery Health: {battery_score}/100 (Anomalies: {battery_anom}, Issues: {battery_issues})
- Brakes Health: {brakes_score}/100 (Anomalies: {brakes_anom}, Issues: {brakes_issues})
- Transmission Health: {transmission_score}/100 (Anomalies: {transmission_anom}, Issues: {transmission_issues})
- Calculated Overall Health Score: {overall_score}/100

Generate the diagnostic health report JSON.
"""


class VehicleHealthAgent(AgentContract):
    """
    Vehicle Health Agent that evaluates telemetry bounds and logged fault codes,
    computes numeric subsystem health indexes (Engine, Battery, Brakes, Transmission),
    and generates consolidated report reviews using Ollama.
    """

    @property
    def name(self) -> str:
        return "vehicle_health_agent"

    def compute_health_scores(self, telemetry: List[Dict[str, Any]], dtcs: List[str]) -> Dict[str, Any]:
        """
        Calculates numeric scores programmatically to ensure deterministic math calculations.
        """
        # Base scores
        engine_score = 100.0
        battery_score = 100.0
        brakes_score = 100.0
        transmission_score = 100.0

        engine_issues = []
        battery_issues = []
        brakes_issues = []
        transmission_issues = []

        engine_anom = 0
        battery_anom = 0
        brakes_anom = 0
        transmission_anom = 0

        # 1. Process active DTCs
        for code in dtcs:
            c = code.upper()
            # Engine fault codes (misfires, coolant sensors, fuel system lean)
            if c.startswith("P03") or c.startswith("P02") or c == "P0171" or c == "P0115":
                engine_score -= 20.0
                engine_issues.append(f"Active Engine DTC: {c}")
                engine_anom += 1
            # Battery/Charging faults
            elif c.startswith("P056") or c == "P0562":
                battery_score -= 25.0
                battery_issues.append(f"Active Charging System DTC: {c}")
                battery_anom += 1
            # Speed sensors/transmission faults
            elif c.startswith("P050") or c.startswith("P07"):
                transmission_score -= 20.0
                transmission_issues.append(f"Active Drivetrain/Transmission DTC: {c}")
                transmission_anom += 1

        # 2. Process Telemetry signals bounds
        for s in telemetry:
            name_lower = str(s.get("name", "")).lower()
            val = float(s.get("value", 0.0))

            if "coolant" in name_lower or "temp" in name_lower:
                if val > 105.0:
                    engine_score -= 15.0
                    engine_issues.append(f"Coolant overheating spike detected: {val}°C")
                    engine_anom += 1
                elif val > 95.0:
                    engine_score -= 5.0
                    engine_issues.append(f"Coolant temperature running hot: {val}°C")

            elif "volt" in name_lower or "battery" in name_lower:
                if val < 11.5:
                    battery_score -= 20.0
                    battery_issues.append(f"Low battery voltage level: {val}V")
                    battery_anom += 1
                elif val < 12.6 and val > 0.1:
                    battery_score -= 5.0
                    battery_issues.append(f"Battery charge state low: {val}V")

            elif "brake" in name_lower:
                if val > 0.95:  # brake pressure fully depressed frequently
                    brakes_score -= 10.0
                    brakes_issues.append(f"Excessive brake pressure detected: {val}")
                    brakes_anom += 1

            elif "rpm" in name_lower or "engine_speed" in name_lower:
                if val > 5500.0:
                    engine_score -= 10.0
                    engine_issues.append(f"High engine redline speed: {val} RPM")
                    engine_anom += 1

        # Clamp scores between 0 and 100
        engine_score = max(0.0, min(100.0, engine_score))
        battery_score = max(0.0, min(100.0, battery_score))
        brakes_score = max(0.0, min(100.0, brakes_score))
        transmission_score = max(0.0, min(100.0, transmission_score))

        # Overall health score is the minimum of critical subsystems
        overall_score = min(engine_score, battery_score, brakes_score, transmission_score)

        def determine_status(score: float) -> str:
            if score >= 90.0:
                return "Excellent"
            elif score >= 75.0:
                return "Good"
            elif score >= 50.0:
                return "Warning"
            return "Critical"

        subsystems = {
            "engine": SubsystemHealth(
                status=determine_status(engine_score),
                score=engine_score,
                anomalies_count=engine_anom,
                issues=engine_issues
            ),
            "battery": SubsystemHealth(
                status=determine_status(battery_score),
                score=battery_score,
                anomalies_count=battery_anom,
                issues=battery_issues
            ),
            "brakes": SubsystemHealth(
                status=determine_status(brakes_score),
                score=brakes_score,
                anomalies_count=brakes_anom,
                issues=brakes_issues
            ),
            "transmission": SubsystemHealth(
                status=determine_status(transmission_score),
                score=transmission_score,
                anomalies_count=transmission_anom,
                issues=transmission_issues
            )
        }

        return {
            "overall_score": overall_score,
            "subsystems": subsystems,
            "engine_score": engine_score,
            "engine_anom": engine_anom,
            "engine_issues": engine_issues,
            "battery_score": battery_score,
            "battery_anom": battery_anom,
            "battery_issues": battery_issues,
            "brakes_score": brakes_score,
            "brakes_anom": brakes_anom,
            "brakes_issues": brakes_issues,
            "transmission_score": transmission_score,
            "transmission_anom": transmission_anom,
            "transmission_issues": transmission_issues,
        }

    async def analyze_health(self, telemetry: List[Dict[str, Any]], dtcs: List[str]) -> VehicleHealthSchema:
        """
        Evaluates signal tables and fault lists, returning the validated VehicleHealthSchema.
        """
        scores = self.compute_health_scores(telemetry, dtcs)

        try:
            llm = ChatOllama(
                model=OLLAMA_MODEL,
                base_url=OLLAMA_BASE_URL,
                temperature=0.0
            )
            structured_llm = llm.with_structured_output(VehicleHealthSchema)

            logger.info("Executing VehicleHealthAgent ChatOllama scoring summary")
            output = await structured_llm.ainvoke([
                SystemMessage(content=HEALTH_SYSTEM_PROMPT),
                HumanMessage(content=HEALTH_USER_PROMPT.format(
                    dtcs=dtcs,
                    engine_score=scores["engine_score"],
                    engine_anom=scores["engine_anom"],
                    engine_issues=scores["engine_issues"],
                    battery_score=scores["battery_score"],
                    battery_anom=scores["battery_anom"],
                    battery_issues=scores["battery_issues"],
                    brakes_score=scores["brakes_score"],
                    brakes_anom=scores["brakes_anom"],
                    brakes_issues=scores["brakes_issues"],
                    transmission_score=scores["transmission_score"],
                    transmission_anom=scores["transmission_anom"],
                    transmission_issues=scores["transmission_issues"],
                    overall_score=scores["overall_score"]
                ))
            ])

            # Enforce programmatic scores to prevent LLM hallucinations
            schema = VehicleHealthSchema(**output) if isinstance(output, dict) else output
            schema.overall_score = scores["overall_score"]
            for sub_name, sub_data in scores["subsystems"].items():
                if sub_name in schema.subsystems:
                    schema.subsystems[sub_name].score = sub_data.score
                    schema.subsystems[sub_name].status = sub_data.status
                    schema.subsystems[sub_name].anomalies_count = sub_data.anomalies_count
                    schema.subsystems[sub_name].issues = sub_data.issues
            return schema

        except Exception as e:
            logger.error("Failed to generate health summary using LLM: %s. Using Python Fallback.", str(e))
            # Fallback
            summary_parts = []
            recs = ["Schedule diagnostic inspection as soon as possible."]
            
            for sub_name, sub_data in scores["subsystems"].items():
                if sub_data.issues:
                    summary_parts.append(f"{sub_name.title()} subsystem is {sub_data.status} ({sub_data.score}/100) due to: {', '.join(sub_data.issues)}.")
                    recs.append(f"Investigate {sub_name} issues: {', '.join(sub_data.issues)}.")
                else:
                    summary_parts.append(f"{sub_name.title()} subsystem is healthy ({sub_data.score}/100).")

            overall_desc = f"Overall vehicle diagnostic health index is rated {scores['overall_score']:.1f}/100."
            full_summary = f"{overall_desc} Subsystem details: {' '.join(summary_parts)}"

            return VehicleHealthSchema(
                overall_score=scores["overall_score"],
                subsystems=scores["subsystems"],
                summary=full_summary,
                recommendations=recs
            )

    async def call(self, state: AgentState) -> Dict[str, Any]:
        """
        Integrates inside the LangGraph workflow.
        """
        logger.info("LangGraph Node: vehicle_health")
        telemetry = state.get("telemetry_summary", {}).get("signals", [])
        faults = state.get("fault_codes", [])

        try:
            health_report = await self.analyze_health(telemetry, faults)
            # Serialize for state dictionary
            health_dict = health_report.model_dump() if hasattr(health_report, "model_dump") else health_report
            
            # Merge health scores into diagnostic report if present
            diag_report = state.get("diagnostic_report") or {}
            if diag_report:
                diag_report["health_scoring"] = health_dict
            
            return {
                "vehicle_health": health_dict,
                "diagnostic_report": diag_report,
                "current_step": "vehicle_health"
            }
        except Exception as e:
            logger.error("Error in vehicle health node: %s", str(e))
            return {
                "errors": [f"Health scoring engine failed: {str(e)}"],
                "current_step": "vehicle_health"
            }
