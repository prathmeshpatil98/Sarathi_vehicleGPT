import os
import logging
from typing import Any, Dict, List
from uuid import UUID

from langgraph.graph import StateGraph, END
from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage

from app.agents.state import AgentState
from app.agents.rca import RootCauseAnalysisAgent
from app.agents.schemas import DiagnosticReportSchema, RCAResultSchema
from app.database.session import AsyncSessionLocal
from app.repositories.vehicle import VehicleRepository
from app.repositories.signal import SignalRepository

logger = logging.getLogger(__name__)

# Default Ollama configurations (overridable via environment)
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3:8b")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")


# --- Node 1: Retrieve Telemetry Node ---
async def retrieve_telemetry_node(state: AgentState) -> Dict[str, Any]:
    """
    Retrieves vehicle information and latest telemetry logs from the database
    to populate context for the generative models.
    """
    vehicle_id = state.get("vehicle_id")
    if not vehicle_id:
        return {
            "errors": ["No vehicle_id provided in state."],
            "current_step": "retrieve_telemetry"
        }

    logger.info("LangGraph Node: retrieve_telemetry for vehicle ID %s", vehicle_id)
    
    try:
        async with AsyncSessionLocal() as session:
            vehicle_repo = VehicleRepository(session)
            signal_repo = SignalRepository(session)

            # 1. Fetch Vehicle detail
            vehicle = await vehicle_repo.get(vehicle_id)
            if not vehicle:
                return {
                    "errors": [f"Vehicle with ID '{vehicle_id}' not found in database."],
                    "current_step": "retrieve_telemetry"
                }

            # 2. Fetch latest telemetry signals (up to 100 entries)
            signals = await signal_repo.get_by_vehicle(vehicle_id, limit=100)
            
            # Group signal readings into simple statistics summaries
            signals_data = []
            for s in signals:
                signals_data.append({
                    "name": s.name,
                    "value": s.value,
                    "timestamp": s.timestamp.isoformat()
                })

            telemetry_summary = {
                "total_signals_retrieved": len(signals),
                "signals": signals_data
            }

            return {
                "vin": vehicle.vin,
                "telemetry_summary": telemetry_summary,
                "current_step": "retrieve_telemetry"
            }

    except Exception as e:
        logger.error("Error in retrieve_telemetry node: %s", str(e))
        return {
            "errors": [f"Database retrieval error: {str(e)}"],
            "current_step": "retrieve_telemetry"
        }


# --- Node 2: Generate Report Node ---
async def generate_report_node(state: AgentState) -> Dict[str, Any]:
    """
    Instructs ChatOllama to analyze telemetry and faults and return
    a structured diagnostic report matching DiagnosticReportSchema.
    """
    logger.info("LangGraph Node: generate_report")
    
    # Initiate Structured Ollama Client
    try:
        llm = ChatOllama(
            model=OLLAMA_MODEL,
            base_url=OLLAMA_BASE_URL,
            temperature=0.0
        )
        # Bind output structure
        structured_llm = llm.with_structured_output(DiagnosticReportSchema)
    except Exception as e:
        return {
            "errors": [f"Failed to initialize ChatOllama client: {str(e)}"],
            "current_step": "generate_report"
        }

    # Format Prompts
    system_prompt = (
        "You are an expert automotive diagnostic AI. Analyze vehicle details, active Diagnostic "
        "Trouble Codes (DTCs), and sensor telemetry logs to produce a structured Diagnostic Report. "
        "Summarize overall status, identify critical faults, list system statuses, and assign severity."
    )
    
    user_prompt = (
        f"Vehicle VIN: {state.get('vin')}\n"
        f"Logged Fault Codes (DTCs): {state.get('fault_codes')}\n"
        f"Telemetry Summary: {state.get('telemetry_summary')}\n"
        f"Subsystem Health Scores: {state.get('vehicle_health')}\n\n"
        "Generate the structured diagnostic report JSON."
    )

    try:
        # Generate structured report from model
        report_output = await structured_llm.ainvoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ])
        
        # In newer langchain, with_structured_output returns the Pydantic model
        report_dict = report_output.model_dump() if hasattr(report_output, "model_dump") else report_output

        return {
            "diagnostic_report": report_dict,
            "current_step": "generate_report"
        }
    except Exception as e:
        logger.warning("Error in generate_report node LLM invocation: %s. Using high-fidelity Heuristic Fallback.", str(e))
        
        fault_codes = state.get("fault_codes", [])
        vin = state.get("vin") or "UNKNOWN"
        vehicle_health = state.get("vehicle_health") or {}
        
        def get_dtc_desc(code: str) -> str:
            c = code.upper()
            if c == "P0300": return "Random/Multiple Cylinder Misfire Detected"
            if c.startswith("P03"): return f"Cylinder {c[-1]} Misfire Detected"
            if c == "P0171": return "System Too Lean (Bank 1)"
            if c == "P0115": return "Engine Coolant Temperature Circuit Malfunction"
            if c == "P0500": return "Vehicle Speed Sensor Malfunction"
            if c == "P0562": return "System Voltage Low"
            return "Unknown System Malfunction"

        critical_issues = [f"{c}: {get_dtc_desc(c)}" for c in fault_codes]
        
        subsystems_data = vehicle_health.get("subsystems", {})
        system_status = {}
        for sub_name, sub_detail in subsystems_data.items():
            if isinstance(sub_detail, dict):
                status = sub_detail.get("status", "Good")
            else:
                status = getattr(sub_detail, "status", "Good")
            system_status[sub_name.title()] = status

        overall_score = vehicle_health.get("overall_score", 100.0)
        if overall_score < 50.0:
            severity = "Critical"
        elif overall_score < 75.0:
            severity = "High"
        elif overall_score < 90.0:
            severity = "Medium"
        else:
            severity = "Low"

        health_summary = vehicle_health.get("summary", "")
        summary = f"Rule-based vehicle diagnostics summary. {health_summary}"
        
        report_dict = {
            "title": f"Vehicle Diagnostics Health Report",
            "summary": summary,
            "critical_issues": critical_issues or ["No critical active fault codes detected."],
            "system_status": system_status or {"Engine": "Healthy", "Electrical": "Healthy"},
            "severity_level": severity
        }
        
        return {
            "diagnostic_report": report_dict,
            "current_step": "generate_report",
            "errors": state.get("errors", []) + [f"LLM warning: {str(e)} (Using Heuristic Fallback)"]
        }


# --- Node 3: Root Cause Analysis Node ---
async def rca_node(state: AgentState) -> Dict[str, Any]:
    """
    Evaluates logged fault codes, telemetry, and system reports to output
    a structured Root Cause Analysis matching RCAResultSchema.
    """
    logger.info("LangGraph Node: rca")
    agent = RootCauseAnalysisAgent()
    return await agent.call(state)


# --- Node 4: Vehicle Health Scoring Node ---
async def vehicle_health_node(state: AgentState) -> Dict[str, Any]:
    """
    Computes deterministic vehicle health scoring across subsystems.
    """
    logger.info("LangGraph Node: vehicle_health")
    from app.agents.health import VehicleHealthAgent
    agent = VehicleHealthAgent()
    return await agent.call(state)


# --- Node 5: RAG Technical Manual Lookup Node ---
async def rag_lookup_node(state: AgentState) -> Dict[str, Any]:
    """
    Performs vector similarity search on DTC manual guides.
    """
    logger.info("LangGraph Node: rag_lookup")
    from app.agents.rag_agent import RAGAgent
    agent = RAGAgent()
    return await agent.call(state)


# --- Routing Logic ---
def route_after_report(state: AgentState) -> str:
    """
    Determines next state: if active DTC fault codes are logged, routes to
    the RCA node. Otherwise, routes directly to END.
    """
    faults = state.get("fault_codes", [])
    if faults and len(faults) > 0:
        return "rca"
    return "__end__"


# --- Graph Construction ---
builder = StateGraph(AgentState)

# Register Nodes
builder.add_node("retrieve_telemetry", retrieve_telemetry_node)
builder.add_node("vehicle_health", vehicle_health_node)
builder.add_node("generate_report", generate_report_node)
builder.add_node("rca", rca_node)
builder.add_node("rag_lookup", rag_lookup_node)

# Set Entry Point
builder.set_entry_point("retrieve_telemetry")

# Define Transitions
builder.add_edge("retrieve_telemetry", "vehicle_health")
builder.add_edge("vehicle_health", "generate_report")

builder.add_conditional_edges(
    "generate_report",
    route_after_report,
    {
        "rca": "rca",
        "__end__": END
    }
)

builder.add_edge("rca", "rag_lookup")
builder.add_edge("rag_lookup", END)

# Compile Diagnostic Workflow Graph
diagnostic_graph = builder.compile()
