import os
import logging
from uuid import UUID
from typing import Dict, List, Optional, Any
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_ollama import ChatOllama

from app.agents.contracts import AgentContract
from app.agents.state import AgentState
from app.agents.schemas import RCAResultSchema
from app.database.session import AsyncSessionLocal
from app.repositories import (
    VehicleRepository,
    SignalRepository,
    FaultCodeRepository,
    RCAResultRepository,
)

logger = logging.getLogger(__name__)

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3:8b")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")


def get_stats(values: List[float]) -> Dict[str, float]:
    """Helper to compute statistics for telemetry streams."""
    if not values:
        return {"min": 0.0, "max": 0.0, "avg": 0.0, "latest": 0.0, "count": 0}
    return {
        "min": min(values),
        "max": max(values),
        "avg": sum(values) / len(values),
        "latest": values[0],
        "count": len(values)
    }


class RootCauseAnalysisAgent(AgentContract):
    """
    RCA Agent that runs statistical evidence processing on vehicle parameters
    (RPM, Speed, Battery Voltage, Coolant Temperature, Brake Signals), calls
    ChatOllama to compute confidence scores, and stores RCA reports in the database.
    """

    @property
    def name(self) -> str:
        return "rca_agent"

    async def call(self, state: AgentState) -> Dict[str, Any]:
        """
        Executes the RCA analysis flow.
        """
        vehicle_id = state.get("vehicle_id")
        if not vehicle_id:
            logger.error("No vehicle_id provided in state for RCA Agent.")
            return {"errors": ["No vehicle_id provided in state for RCA."]}

        logger.info("Executing RootCauseAnalysisAgent for vehicle ID %s", vehicle_id)

        fault_code_list = []
        anomalies = []
        active_faults = []
        try:
            async with AsyncSessionLocal() as session:
                # 1. Instantiate repositories
                signal_repo = SignalRepository(session)
                fault_repo = FaultCodeRepository(session)
                rca_repo = RCAResultRepository(session)

                # 2. Collect Evidence: Telemetry and Fault Codes
                signals = await signal_repo.get_by_vehicle(vehicle_id, limit=500)
                active_faults = await fault_repo.get_by_vehicle(vehicle_id, active_only=True, limit=50)

                # 3. Analyze Signals (RPM, Speed, Battery Voltage, Coolant Temperature, Brake Signals)
                rpm_vals = []
                speed_vals = []
                voltage_vals = []
                coolant_vals = []
                brake_vals = []

                for s in signals:
                    name_lower = s.name.lower()
                    if any(k in name_lower for k in ("rpm", "engine_speed", "engine_rpm")):
                        rpm_vals.append(s.value)
                    elif any(k in name_lower for k in ("speed", "vehicle_speed", "speed_kmh")):
                        speed_vals.append(s.value)
                    elif any(k in name_lower for k in ("voltage", "battery")):
                        voltage_vals.append(s.value)
                    elif any(k in name_lower for k in ("coolant", "temp")):
                        coolant_vals.append(s.value)
                    elif any(k in name_lower for k in ("brake", "pedal", "brake_switch")):
                        brake_vals.append(s.value)

                # Compute statistics
                rpm_stats = get_stats(rpm_vals)
                speed_stats = get_stats(speed_vals)
                voltage_stats = get_stats(voltage_vals)
                coolant_stats = get_stats(coolant_vals)
                brake_stats = get_stats(brake_vals)

                # Evaluate specific anomalies
                anomalies = []
                if voltage_vals:
                    avg_v = voltage_stats["avg"]
                    if avg_v < 11.5:
                        anomalies.append(f"Low battery voltage detected (average: {avg_v:.2f}V). Possible alternator or battery degradation.")
                    elif avg_v < 13.0 and rpm_stats["avg"] > 1000:
                        anomalies.append(f"Low charging system voltage (average: {avg_v:.2f}V) while engine is active.")

                if coolant_vals:
                    max_c = coolant_stats["max"]
                    if max_c > 100.0:
                        anomalies.append(f"Engine coolant overheating warning (maximum: {max_c:.1f}°C).")

                if rpm_vals and speed_vals:
                    avg_rpm = rpm_stats["avg"]
                    avg_speed = speed_stats["avg"]
                    if avg_rpm > 2500.0 and avg_speed < 5.0:
                        anomalies.append(f"High engine revving ({avg_rpm:.0f} RPM) while vehicle is stationary ({avg_speed:.1f} km/h). Potential drivetrain/transmission slippage.")

                if brake_vals and speed_vals:
                    avg_brake = brake_stats["avg"]
                    avg_speed = speed_stats["avg"]
                    if avg_brake > 0.5 and avg_speed > 30.0:
                        anomalies.append(f"Brake pedal frequently active (average: {avg_brake:.2f}) at high vehicle speeds.")

                # Fault codes summary
                fault_code_list = [f.code for f in active_faults]

                # 4. Initiate Structured Ollama Client
                llm = ChatOllama(
                    model=OLLAMA_MODEL,
                    base_url=OLLAMA_BASE_URL,
                    temperature=0.0
                )
                structured_llm = llm.with_structured_output(RCAResultSchema)

                # Format prompts
                system_prompt = (
                    "You are an expert automotive mechanical diagnostics engineer. "
                    "Analyze logged DTCs, telemetry logs, and telemetry warnings to determine the root cause, "
                    "assign a confidence score, and suggest actionable repair recommendations."
                )

                user_prompt = (
                    f"Logged Fault Codes (DTCs): {fault_code_list}\n"
                    f"Telemetry Analysis:\n"
                    f"  - RPM Stats: {rpm_stats}\n"
                    f"  - Speed Stats: {speed_stats}\n"
                    f"  - Battery Voltage Stats: {voltage_stats}\n"
                    f"  - Coolant Temperature Stats: {coolant_stats}\n"
                    f"  - Brake Signals Stats: {brake_stats}\n\n"
                    f"Flagged Anomalies:\n"
                    f"{os.linesep.join('- ' + a for a in anomalies) if anomalies else '- None'}\n\n"
                    f"Prior Diagnostic Summary Context: {state.get('diagnostic_report', {}).get('summary', 'None')}\n\n"
                    "Generate the structured root cause analysis JSON."
                )

                # Run ChatOllama
                rca_output = await structured_llm.ainvoke([
                    SystemMessage(content=system_prompt),
                    HumanMessage(content=user_prompt)
                ])

                # Dump Pydantic model response to dict
                rca_dict = rca_output.model_dump() if hasattr(rca_output, "model_dump") else rca_output

                # 5. Persist RCA Report to DB
                fault_code_id = active_faults[0].id if active_faults else None
                rca_record = {
                    "vehicle_id": vehicle_id,
                    "fault_code_id": fault_code_id,
                    "root_cause": rca_dict["root_cause"],
                    "confidence_score": rca_dict["confidence_score"],
                    "recommendations": rca_dict["recommendations"]
                }
                
                created_record = await rca_repo.create(rca_record)
                
                # Merge generated record IDs into output state
                rca_dict["id"] = str(created_record.id) if hasattr(created_record, "id") else None

                return {
                    "rca_result": rca_dict,
                    "current_step": "rca"
                }

        except Exception as e:
            logger.warning("RootCauseAnalysisAgent LLM invocation failed: %s. Using high-fidelity Python Heuristic Fallback.", str(e))
            try:
                # Compile fallback root cause description
                primary_code = fault_code_list[0] if fault_code_list else "UNKNOWN"
                
                # Dynamic cause analysis mapping based on code and anomalies
                cause_mapping = {
                    "P0300": "Multiple cylinder misfire detected, typically due to ignition system wear, vacuum leak, or low system operating voltage.",
                    "P0171": "System too lean on Bank 1. Indicated by fuel trim imbalances, likely caused by an intake vacuum leak, mass airflow sensor contamination, or fuel pressure drop.",
                    "P0115": "Coolant temperature circuit malfunction. Erratic sensor readings indicate circuit open/short or sensor element degradation.",
                    "P0500": "Vehicle speed sensor circuit fault. Signal loss detected, potentially due to speed sensor failure or wiring harness abrasion.",
                    "P0562": "Low system voltage detected. Charging voltage average is below 13.0V, typically caused by alternator diode degradation or battery cell aging."
                }
                
                # Refine based on warnings
                root_cause = cause_mapping.get(primary_code, "Vehicle diagnostics fault. Telemetric parameters deviate from nominal threshold boundaries.")
                if anomalies:
                    root_cause += f" Flagged telemetry warning: {anomalies[0]}"
                
                # Actions/Recommendations list
                recs = [f"Connect OBD scanner and perform freeze frame diagnostic analysis for DTC {primary_code}."]
                if primary_code == "P0300":
                    recs.extend([
                        "Inspect spark plugs, ignition coils, and ignition wires for wear or damage.",
                        "Check fuel pressure and verify injector spray pattern.",
                        "Test for intake manifold vacuum leaks."
                    ])
                elif primary_code == "P0171":
                    recs.extend([
                        "Inspect air intake ducting and manifold for vacuum leaks.",
                        "Clean or replace the Mass Airflow (MAF) sensor.",
                        "Verify fuel pump flow rate and regulator pressure."
                    ])
                elif primary_code == "P0115":
                    recs.extend([
                        "Test coolant temperature sensor resistance values at various engine temperatures.",
                        "Check sensor connector for corrosion or loose terminals.",
                        "Inspect wiring harness routing back to PCM."
                    ])
                elif primary_code == "P0562":
                    recs.extend([
                        "Measure alternator charging voltage under full electrical load.",
                        "Check battery state-of-charge and perform load test.",
                        "Clean and tighten battery terminal clamps and ground strap."
                    ])
                else:
                    recs.append("Check wiring connections and test sensor circuit voltages.")

                rca_dict = {
                    "root_cause": root_cause,
                    "confidence_score": 0.85,
                    "underlying_fault_codes": fault_code_list,
                    "recommendations": recs
                }

                # Try to persist fallback RCA to DB
                async with AsyncSessionLocal() as session:
                    rca_repo = RCAResultRepository(session)
                    fault_code_id = active_faults[0].id if active_faults else None
                    rca_record = {
                        "vehicle_id": vehicle_id,
                        "fault_code_id": fault_code_id,
                        "root_cause": rca_dict["root_cause"],
                        "confidence_score": rca_dict["confidence_score"],
                        "recommendations": rca_dict["recommendations"]
                    }
                    created_record = await rca_repo.create(rca_record)
                    rca_dict["id"] = str(created_record.id) if hasattr(created_record, "id") else None
                    await session.commit()
                
                return {
                    "rca_result": rca_dict,
                    "current_step": "rca",
                    "errors": state.get("errors", []) + [f"RCA LLM warning: {str(e)} (Using Heuristic Fallback)"]
                }
                
            except Exception as fallback_err:
                logger.error("RCA agent fallback logic also failed: %s", str(fallback_err))
                return {
                    "errors": state.get("errors", []) + [f"RCA LLM error: {str(e)}", f"Fallback error: {str(fallback_err)}"],
                    "current_step": "rca"
                }
