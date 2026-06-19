import re
import logging
from datetime import datetime
from uuid import UUID
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.planner import QueryPlan, QueryStep, FilterCondition
from app.repositories import (
    VehicleRepository,
    SignalRepository,
    SignalMetadataRepository,
    FaultCodeRepository,
    UploadRepository,
    ReportRepository,
    RCAResultRepository,
)

logger = logging.getLogger(__name__)


class QueryExecutionError(Exception):
    """Raised when query execution or step referencing fails."""
    pass


class StepResult(BaseModel):
    """
    JSON-serializable execution result for an individual query plan step.
    """
    step_index: int = Field(description="The index of the executed step.")
    entity: str = Field(description="The target entity/table queried.")
    operation: str = Field(description="The operation type performed: fetch, count, aggregate.")
    results: Any = Field(description="The actual data result (list of dicts, dict, or scalar).")
    count: int = Field(description="The number of records returned/affected.")


class QueryExecutionResult(BaseModel):
    """
    Structured execution output for the entire query plan run.
    """
    original_question: str = Field(description="The user's original question.")
    success: bool = Field(description="Indicates if the query plan executed without errors.")
    step_results: List[StepResult] = Field(default_factory=list, description="List of results per step.")
    errors: List[str] = Field(default_factory=list, description="Collection of execution errors if success is False.")
    execution_explanation: str = Field(description="Explanation of the query execution execution summary.")


def serialize_row(instance: Any) -> Dict[str, Any]:
    """
    Converts a SQLAlchemy model instance into a JSON-serializable dictionary.
    Handles Datetime instances and UUID primary keys/foreign keys.
    """
    if instance is None:
        return {}
    
    result = {}
    for column in instance.__table__.columns:
        value = getattr(instance, column.name)
        if isinstance(value, datetime):
            result[column.name] = value.isoformat()
        elif isinstance(value, UUID):
            result[column.name] = str(value)
        else:
            result[column.name] = value
            
    return result


def resolve_value(val: Any, step_results: List[StepResult]) -> Any:
    """
    Resolves dynamic step reference strings like `$step_0.id` to the values
    returned in previous step results.
    """
    if not isinstance(val, str) or not val.startswith("$"):
        return val

    # Matches $step_<index>.<field>
    match = re.match(r"^\$step_(\d+)\.(.+)$", val)
    if not match:
        return val

    step_idx = int(match.group(1))
    field = match.group(2)

    if step_idx >= len(step_results):
        raise QueryExecutionError(
            f"Step reference '{val}' index out of bounds. Only {len(step_results)} steps executed so far."
        )

    prev_step_data = step_results[step_idx]
    prev_results = prev_step_data.results

    # Retrieve field from the previous results
    if isinstance(prev_results, list):
        if not prev_results:
            raise QueryExecutionError(f"Step reference '{val}' refers to empty results from step {step_idx}.")
        # Default to first row's field
        first_item = prev_results[0]
        if isinstance(first_item, dict) and field in first_item:
            return first_item[field]
        else:
            raise QueryExecutionError(f"Field '{field}' not found in first item of step {step_idx} results.")
    elif isinstance(prev_results, dict):
        if field in prev_results:
            return prev_results[field]
        else:
            raise QueryExecutionError(f"Field '{field}' not found in step {step_idx} results dict.")
    else:
        # Scalar result
        raise QueryExecutionError(f"Step reference '{val}' refers to a scalar result at step {step_idx} (cannot extract '{field}').")


def apply_filter(model_class: Any, cond: FilterCondition, step_results: List[StepResult]) -> Any:
    """
    Translates a FilterCondition into a SQLAlchemy binary expression.
    """
    value = resolve_value(cond.value, step_results)
    
    model_attr = getattr(model_class, cond.field, None)
    if model_attr is None:
        raise QueryExecutionError(f"Field '{cond.field}' not found on model '{model_class.__name__}'.")

    # Apply comparison operator
    if cond.operator == "eq":
        return model_attr == value
    elif cond.operator == "ne":
        return model_attr != value
    elif cond.operator == "gt":
        return model_attr > value
    elif cond.operator == "gte":
        return model_attr >= value
    elif cond.operator == "lt":
        return model_attr < value
    elif cond.operator == "lte":
        return model_attr <= value
    elif cond.operator == "in":
        if not isinstance(value, (list, tuple)):
            raise QueryExecutionError(f"Operator 'in' requires list or tuple value, got {type(value).__name__}.")
        return model_attr.in_(value)
    elif cond.operator == "like":
        if not isinstance(value, str):
            raise QueryExecutionError(f"Operator 'like' requires string value, got {type(value).__name__}.")
        return model_attr.ilike(value)
    else:
        raise QueryExecutionError(f"Unsupported operator '{cond.operator}' in filter condition.")


class QueryExecutionService:
    """
    Query Execution Service that translates validated QueryPlan steps
    into actual SQLAlchemy database operations and returns structured JSON.
    """
    
    ENTITY_REPO_MAP = {
        "vehicles": VehicleRepository,
        "signals": SignalRepository,
        "signal_metadata": SignalMetadataRepository,
        "fault_codes": FaultCodeRepository,
        "uploads": UploadRepository,
        "reports": ReportRepository,
        "rca_results": RCAResultRepository,
    }

    def __init__(self, session: AsyncSession):
        self.session = session

    async def execute(self, plan: QueryPlan) -> QueryExecutionResult:
        """
        Executes a validated QueryPlan step-by-step and returns structured results.
        """
        step_results: List[StepResult] = []
        
        try:
            for idx, step in enumerate(plan.steps):
                # 1. Resolve repository for target entity
                repo_class = self.ENTITY_REPO_MAP.get(step.entity)
                if not repo_class:
                    raise QueryExecutionError(f"Step {idx}: Repository not mapped for entity '{step.entity}'.")
                
                # Instantiate repository with our session
                repo = repo_class(self.session)
                model_class = repo.model
                
                # 2. Build filters
                filter_clauses = []
                for f in step.filters:
                    clause = apply_filter(model_class, f, step_results)
                    filter_clauses.append(clause)
                
                # 3. Perform database operations based on step.operation
                if step.operation == "fetch":
                    stmt = select(model_class)
                    if filter_clauses:
                        stmt = stmt.where(and_(*filter_clauses))
                    if step.limit:
                        stmt = stmt.limit(step.limit)
                        
                    db_res = await self.session.execute(stmt)
                    rows = db_res.scalars().all()
                    
                    serialized_rows = [serialize_row(row) for row in rows]
                    
                    step_results.append(StepResult(
                        step_index=idx,
                        entity=step.entity,
                        operation=step.operation,
                        results=serialized_rows,
                        count=len(serialized_rows)
                    ))
                    
                elif step.operation == "count":
                    stmt = select(func.count()).select_from(model_class)
                    if filter_clauses:
                        stmt = stmt.where(and_(*filter_clauses))
                        
                    db_res = await self.session.execute(stmt)
                    count_val = db_res.scalar() or 0
                    
                    step_results.append(StepResult(
                        step_index=idx,
                        entity=step.entity,
                        operation=step.operation,
                        results=count_val,
                        count=1
                    ))
                    
                elif step.operation == "aggregate":
                    func_map = {
                        "avg": func.avg,
                        "min": func.min,
                        "max": func.max,
                        "sum": func.sum,
                        "count": func.count
                    }
                    agg_func = func_map.get(step.aggregation_func)
                    if not agg_func:
                        raise QueryExecutionError(f"Step {idx}: Unsupported aggregation function '{step.aggregation_func}'.")
                        
                    agg_col = getattr(model_class, step.aggregation_target, None)
                    if agg_col is None:
                        raise QueryExecutionError(f"Step {idx}: Aggregation target '{step.aggregation_target}' not found on {step.entity}.")
                        
                    stmt = select(agg_func(agg_col)).select_from(model_class)
                    if filter_clauses:
                        stmt = stmt.where(and_(*filter_clauses))
                        
                    db_res = await self.session.execute(stmt)
                    agg_val = db_res.scalar()
                    
                    # Formatting values
                    if agg_val is not None:
                        if isinstance(agg_val, (int, float)):
                            formatted_val = agg_val
                        else:
                            try:
                                formatted_val = float(agg_val)
                            except (ValueError, TypeError):
                                formatted_val = str(agg_val)
                    else:
                        formatted_val = None
                        
                    step_results.append(StepResult(
                        step_index=idx,
                        entity=step.entity,
                        operation=step.operation,
                        results=formatted_val,
                        count=1
                    ))
                    
                else:
                    raise QueryExecutionError(f"Step {idx}: Unsupported operation '{step.operation}'.")
                    
            explanation = f"Successfully executed all {len(plan.steps)} steps of the query plan."
            return QueryExecutionResult(
                original_question=plan.original_question,
                success=True,
                step_results=step_results,
                execution_explanation=explanation
            )
            
        except Exception as e:
            err_msg = str(e)
            logger.error("Query execution failed: %s", err_msg)
            return QueryExecutionResult(
                original_question=plan.original_question,
                success=False,
                errors=[err_msg],
                execution_explanation=f"Query execution failed: {err_msg}"
            )
