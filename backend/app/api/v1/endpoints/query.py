import logging
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field

from app.database.session import get_async_session
from app.auth.security import get_current_user
from app.agents import (
    QueryPlannerService,
    QueryExecutionService,
    QueryExecutionResult,
    QueryValidationAgent,
    ChartGenerationAgent,
    ChartGenerationSchema,
    VehicleInsightsAgent
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/query", tags=["query"])


class QueryRequest(BaseModel):
    """Natural language database query request payload."""
    question: str = Field(..., description="The vehicle or sensor query in natural language.")


class QueryPipelineResponse(BaseModel):
    """
    Consolidated response representing the output of the full multi-agent NL-to-SQL-to-Visualization pipeline.
    """
    original_question: str = Field(description="The user's original natural language question.")
    success: bool = Field(description="Whether the entire query and analysis pipeline succeeded.")
    plan_explanation: str = Field(description="Plan explanation of logical steps.")
    query_plan: Dict[str, Any] = Field(description="The compiled structured query steps.")
    query_result: QueryExecutionResult = Field(description="The raw PostgreSQL data results.")
    visualization: Optional[ChartGenerationSchema] = Field(default=None, description="Automatically chosen chart and insights.")
    errors: List[str] = Field(default_factory=list, description="List of pipeline errors.")


@router.post("", response_model=QueryPipelineResponse, status_code=status.HTTP_200_OK)
async def execute_query(
    payload: QueryRequest,
    db: AsyncSession = Depends(get_async_session),
    current_user: str = Depends(get_current_user)
) -> QueryPipelineResponse:
    """
    Translates a natural language question into a validated query plan,
    executes it against PostgreSQL, generates Plotly visualizations,
    and synthesizes data-backed insights automatically.
    Requires JWT authorization.
    """
    logger.info("Technician %s initiating query pipeline: '%s'", current_user, payload.question)
    
    # 1. Initialize all required agents and services
    planner = QueryPlannerService()
    validator = QueryValidationAgent()
    executor = QueryExecutionService(db)
    chart_agent = ChartGenerationAgent()
    insights_agent = VehicleInsightsAgent()

    errors = []
    
    try:
        # 2. Query Planner Agent - Translate NL to structured steps plan
        plan = await planner.plan(payload.question)
        
        # 3. Query Validation Agent - Explicit security and bounds checking
        try:
            validator.validate_plan(plan)
        except Exception as val_err:
            logger.error("Query Validation Agent failed: %s", str(val_err))
            return QueryPipelineResponse(
                original_question=payload.question,
                success=False,
                plan_explanation="Failed security validation checking.",
                query_plan={},
                query_result=QueryExecutionResult(
                    original_question=payload.question,
                    success=False,
                    errors=[str(val_err)],
                    execution_explanation="Security validation failed."
                ),
                errors=[f"Validation error: {str(val_err)}"]
            )

        # 4. Query Execution Agent - Run plan steps against PostgreSQL
        exec_res = await executor.execute(plan)
        is_success = exec_res.success if hasattr(exec_res, "success") else exec_res.get("success", False)
        exec_errors = exec_res.errors if hasattr(exec_res, "errors") else exec_res.get("errors", [])
        
        if not is_success:
            return QueryPipelineResponse(
                original_question=payload.question,
                success=False,
                plan_explanation=plan.explanation,
                query_plan=plan.model_dump() if hasattr(plan, "model_dump") else plan,
                query_result=exec_res,
                errors=exec_errors
            )

        # 5. Extract rows for visualization & insights
        # Look for the last step that returned a list of rows
        target_rows = []
        step_results = exec_res.step_results if hasattr(exec_res, "step_results") else exec_res.get("step_results", [])
        for step in reversed(step_results):
            step_res = step.results if hasattr(step, "results") else step.get("results")
            if isinstance(step_res, list) and len(step_res) > 0:
                target_rows = step_res
                break

        # 6. Chart Generation Agent & Insights Agent
        vis_output = None
        if target_rows:
            try:
                # Generate Chart spec and programmatic insights
                vis_output = await chart_agent.generate_spec(target_rows, intent=plan.explanation)
                
                # Further refine insights by running them through InsightsAgent if applicable
                dataset_summary = {
                    "query": payload.question,
                    "rows_count": len(target_rows),
                    "statistics": [k.model_dump() for k in vis_output.kpis] if vis_output.kpis else [],
                    "sample_records": target_rows[:10]
                }
                
                ref_insights = await insights_agent.analyze_dataset(dataset_summary)
                
                # Merge deep insights and recommendations
                if ref_insights:
                    vis_output.insights.extend([f.observation for f in ref_insights.key_findings])
                    vis_output.recommendations.extend(ref_insights.recommendations)
                    # Unique list preserve
                    vis_output.insights = list(dict.fromkeys(vis_output.insights))
                    vis_output.recommendations = list(dict.fromkeys(vis_output.recommendations))
            except Exception as e:
                logger.warning("Visual/Insights generation agents failed: %s. Continuing with raw data only.", str(e))
                errors.append(f"Visualizer/Insights warning: {str(e)}")

        return QueryPipelineResponse(
            original_question=payload.question,
            success=True,
            plan_explanation=plan.explanation,
            query_plan=plan.model_dump() if hasattr(plan, "model_dump") else plan,
            query_result=exec_res,
            visualization=vis_output,
            errors=errors
        )

    except Exception as e:
        logger.error("NL query pipeline crashed: %s", str(e))
        return QueryPipelineResponse(
            original_question=payload.question,
            success=False,
            plan_explanation="Pipeline crashed during execution.",
            query_plan={},
            query_result=QueryExecutionResult(
                original_question=payload.question,
                success=False,
                errors=[str(e)],
                execution_explanation="Execution pipeline crashed."
            ),
            errors=[str(e)]
        )
