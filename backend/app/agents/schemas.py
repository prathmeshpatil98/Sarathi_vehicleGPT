from typing import List, Dict
from pydantic import BaseModel, Field


class DiagnosticReportSchema(BaseModel):
    """
    Structured schema representing a generated vehicle health diagnostic report.
    Used for structured LLM generation.
    """
    title: str = Field(
        description="Descriptive, concise title of the vehicle health report."
    )
    summary: str = Field(
        description="A high-level executive summary of the vehicle's diagnostic health."
    )
    critical_issues: List[str] = Field(
        default_factory=list,
        description="List of urgent issues or fault codes that require immediate intervention."
    )
    system_status: Dict[str, str] = Field(
        default_factory=dict,
        description="Mapping of subsystem names (e.g., Engine, Exhaust, Fuel, Brakes) to their statuses (e.g., Healthy, Faulty, Degraded)."
    )
    severity_level: str = Field(
        description="Overall diagnostic severity level. Allowed values: Low, Medium, High, Critical."
    )


class RCAResultSchema(BaseModel):
    """
    Structured schema representing Root Cause Analysis (RCA) outcomes for logged faults.
    """
    root_cause: str = Field(
        description="Detailed explanation of the hypothesized root cause triggering the fault codes."
    )
    confidence_score: float = Field(
        description="A confidence score between 0.0 and 1.0 indicating AI model certainty of this root cause."
    )
    underlying_fault_codes: List[str] = Field(
        default_factory=list,
        description="Fault codes (DTCs) that are directly explained by this root cause."
    )
    recommendations: List[str] = Field(
        default_factory=list,
        description="List of actionable, ordered remediation and repair recommendations."
    )
