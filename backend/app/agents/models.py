from typing import List, Optional, Dict, Any
from uuid import UUID
from pydantic import BaseModel, Field

from app.agents.schemas import DiagnosticReportSchema, RCAResultSchema


class AgentInput(BaseModel):
    """
    Input schema for triggering the LangGraph diagnostic workflow.
    """
    vehicle_id: UUID = Field(
        description="The unique identifier of the target vehicle to diagnose."
    )
    fault_codes: List[str] = Field(
        default_factory=list,
        description="Optional list of Diagnostic Trouble Codes (DTCs) logged by the vehicle."
    )


class AgentOutput(BaseModel):
    """
    Final output schema returned after running the diagnostic graph.
    """
    vehicle_id: UUID = Field(
        description="The unique identifier of the diagnosed vehicle."
    )
    vin: Optional[str] = Field(
        default=None,
        description="The Vehicle Identification Number (VIN) of the diagnosed vehicle."
    )
    diagnostic_report: Optional[DiagnosticReportSchema] = Field(
        default=None,
        description="The generated vehicle health report summary."
    )
    rca_result: Optional[RCAResultSchema] = Field(
        default=None,
        description="The Root Cause Analysis outcomes and actionable recommendations."
    )
    vehicle_health: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Deterministic health scores computed across subsystems."
    )
    rag_manual_reference: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Technical manual troubleshooting details fetched using RAG."
    )
    errors: List[str] = Field(
        default_factory=list,
        description="List of execution errors encountered during the diagnostic run."
    )
