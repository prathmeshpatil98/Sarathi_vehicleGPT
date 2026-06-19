import logging
from fastapi import APIRouter, Depends, status, HTTPException
from app.agents import diagnostic_graph, AgentInput, AgentOutput
from app.auth.security import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/process", tags=["process"])


@router.post("", response_model=AgentOutput, status_code=status.HTTP_200_OK)
async def process_diagnostics(
    payload: AgentInput,
    current_user: str = Depends(get_current_user)
) -> AgentOutput:
    """
    Triggers the LangGraph multi-agent diagnostic pipeline for a target vehicle.
    Queries telemetry, generates a diagnostic report, and executes Root Cause Analysis.
    Requires JWT authorization.
    """
    logger.info("Technician %s triggering diagnostic workflow for vehicle %s", current_user, payload.vehicle_id)

    # Initialize shared workflow state
    initial_state = {
        "messages": [],
        "vehicle_id": payload.vehicle_id,
        "vin": None,
        "telemetry_summary": {},
        "fault_codes": payload.fault_codes,
        "diagnostic_report": None,
        "rca_result": None,
        "vehicle_health": None,
        "rag_manual_reference": None,
        "errors": [],
        "current_step": "start"
    }

    try:
        # Execute compiled LangGraph workflow asynchronously
        final_state = await diagnostic_graph.ainvoke(initial_state)
        
        # Compile response matching output model
        output = AgentOutput(
            vehicle_id=payload.vehicle_id,
            vin=final_state.get("vin"),
            diagnostic_report=final_state.get("diagnostic_report"),
            rca_result=final_state.get("rca_result"),
            vehicle_health=final_state.get("vehicle_health"),
            rag_manual_reference=final_state.get("rag_manual_reference"),
            errors=final_state.get("errors", [])
        )
        return output

    except Exception as e:
        logger.error("Diagnostic graph workflow run failed: %s", str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Diagnostic workflow execution failed: {str(e)}"
        )
