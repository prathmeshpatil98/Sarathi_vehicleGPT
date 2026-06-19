from typing import TypedDict, List, Dict, Any, Annotated, Optional
from uuid import UUID
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """
    Shared state container of the LangGraph diagnostics workflow.
    Tracks state modifications and chat histories across different agent nodes.
    """
    # Chat conversation history (appends new messages automatically via reducer)
    messages: Annotated[List[BaseMessage], add_messages]
    
    # Target vehicle context
    vehicle_id: Optional[UUID]
    vin: Optional[str]
    
    # Ingested and parsed data context
    telemetry_summary: Dict[str, Any]
    fault_codes: List[str]  # e.g., ["P0300", "P0171"]
    
    # Generated outputs
    diagnostic_report: Optional[Dict[str, Any]]
    rca_result: Optional[Dict[str, Any]]
    vehicle_insights: Optional[Dict[str, Any]]
    vehicle_health: Optional[Dict[str, Any]]
    rag_manual_reference: Optional[Dict[str, Any]]
    
    # Pipeline execution tracking
    errors: List[str]
    current_step: str
