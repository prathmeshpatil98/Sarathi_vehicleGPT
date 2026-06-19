import logging
from uuid import UUID
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_async_session
from app.auth.security import get_current_user
from app.repositories import ReportRepository
from app.agents import VehicleInsightsAgent, VehicleInsightsSchema
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/report", tags=["report"])


class ReportResponse(BaseModel):
    """Pydantic schema representing a retrieved diagnostic report record."""
    id: str = Field(description="The unique report ID.")
    vehicle_id: str = Field(description="The linked vehicle ID.")
    title: str = Field(description="Title of the report.")
    summary: Optional[str] = Field(None, description="Executive summary of the report.")
    content: Any = Field(description="Detailed structured analysis contents.")
    created_at: str = Field(description="Timestamp of report creation.")


class InsightsRequest(BaseModel):
    """Payload to trigger VehicleInsightsAgent analysis directly."""
    dataset: Dict[str, Any] = Field(..., description="The structured JSON telemetry/fault code dataset to analyze.")


@router.get("/{vehicle_id}", response_model=List[ReportResponse], status_code=status.HTTP_200_OK)
async def get_vehicle_reports(
    vehicle_id: UUID,
    db: AsyncSession = Depends(get_async_session),
    current_user: str = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """
    Fetches all diagnostic health reports linked to a vehicle, sorted newest first.
    Requires JWT authorization.
    """
    logger.info("Technician %s fetching diagnostic reports for vehicle %s", current_user, vehicle_id)
    
    repo = ReportRepository(db)
    try:
        reports = await repo.get_by_vehicle(vehicle_id)
        
        # Serialize report rows
        serialized = []
        for r in reports:
            serialized.append({
                "id": str(r.id),
                "vehicle_id": str(r.vehicle_id),
                "title": r.title,
                "summary": r.summary,
                "content": r.content,
                "created_at": r.created_at.isoformat()
            })
            
        return serialized
    except Exception as e:
        logger.error("Failed to query reports from database: %s", str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch reports: {str(e)}"
        )


@router.post("/insights", response_model=VehicleInsightsSchema, status_code=status.HTTP_200_OK)
async def generate_vehicle_insights(
    payload: InsightsRequest,
    current_user: str = Depends(get_current_user)
) -> VehicleInsightsSchema:
    """
    Invokes the VehicleInsightsAgent to analyze a raw JSON telemetry dataset,
    returning an Executive Summary, Key Findings, Risks, and Recommendations.
    Requires JWT authorization.
    """
    logger.info("Technician %s running direct insights analysis over JSON dataset", current_user)
    
    agent = VehicleInsightsAgent()
    try:
        insights = await agent.analyze_dataset(payload.dataset)
        return insights
    except Exception as e:
        logger.error("Insights generation analysis failed: %s", str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Insights analysis execution failed: {str(e)}"
        )
