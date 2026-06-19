import os
import re
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator

from langchain_core.prompts import ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate
from langchain_ollama import ChatOllama

logger = logging.getLogger(__name__)


# --- 1. Custom Exceptions ---
class PlannerValidationError(Exception):
    """Raised when generated query plan validation fails validation checks."""
    pass


# --- 2. Pydantic Output Schemas ---
class FilterCondition(BaseModel):
    """
    Filter condition to narrow database queries.
    """
    field: str = Field(
        description="The table attribute/field name to filter on (e.g., 'vin', 'name', 'code', 'status', 'timestamp')."
    )
    operator: Literal["eq", "ne", "gt", "gte", "lt", "lte", "in", "like"] = Field(
        description="The filter comparison operator."
    )
    value: Any = Field(
        description="The filter query parameter value. Must match target column type. E.g. Specific VIN string, signal name, or number."
    )

    @field_validator("field")
    @classmethod
    def validate_field_name(cls, v: str) -> str:
        # Simple sanitize regex
        if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*$", v):
            raise ValueError(f"Invalid column/field identifier: '{v}'")
        return v.strip().lower()


class QueryStep(BaseModel):
    """
    An individual sequential database retrieval step inside a query plan.
    """
    entity: Literal["vehicles", "signals", "signal_metadata", "fault_codes", "uploads", "reports", "rca_results"] = Field(
        description="Target database table/entity to retrieve data from."
    )
    operation: Literal["fetch", "aggregate", "count"] = Field(
        description="Read action. 'fetch' pulls records, 'aggregate' applies aggregate math, 'count' tallies rows."
    )
    filters: List[FilterCondition] = Field(
        default_factory=list,
        description="Optional query filter clauses."
    )
    aggregation_func: Optional[Literal["avg", "min", "max", "sum", "count"]] = Field(
        default=None,
        description="Aggregation mathematical function. Required if operation is 'aggregate'."
    )
    aggregation_target: Optional[str] = Field(
        default=None,
        description="The column name to aggregate (e.g., 'value' for signals, 'confidence_score' for rca_results)."
    )
    limit: Optional[int] = Field(
        default=100,
        description="Max rows limit."
    )


class QueryPlan(BaseModel):
    """
    Structured response representing the full JSON Query Plan to resolve a user's question.
    """
    original_question: str = Field(
        description="The user's original natural language question."
    )
    steps: List[QueryStep] = Field(
        description="Sequential list of query steps to resolve the question in order."
    )
    explanation: str = Field(
        description="Brief natural language explanation of how the plan answers the question."
    )


# --- 3. Validation Logic ---
class QueryPlanValidator:
    """
    Performs validation checks on generated query plans to prevent errors and SQL injection.
    """
    SQL_INJECTION_RE = re.compile(
        r"(\b(SELECT|UNION|INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|TRUNCATE|EXEC)\b)|(--)|(/\*)|(OR\s+1\s*=\s*1)", 
        re.IGNORECASE
    )

    VALID_FIELDS = {
        "vehicles": {"id", "vin", "make", "model", "year", "created_at", "updated_at"},
        "signals": {"id", "vehicle_id", "name", "value", "timestamp", "created_at", "updated_at"},
        "signal_metadata": {"id", "name", "unit", "data_type", "description", "created_at", "updated_at"},
        "fault_codes": {"id", "vehicle_id", "code", "description", "status", "timestamp", "created_at", "updated_at"},
        "uploads": {"id", "vehicle_id", "filename", "file_path", "file_size", "status", "error_message", "created_at", "updated_at"},
        "reports": {"id", "vehicle_id", "title", "summary", "content", "created_at", "updated_at"},
        "rca_results": {"id", "vehicle_id", "fault_code_id", "root_cause", "confidence_score", "recommendations", "created_at", "updated_at"}
    }

    @classmethod
    def validate(cls, plan: QueryPlan) -> None:
        """
        Validates a completed QueryPlan object. Raises PlannerValidationError on failure.
        """
        if not plan.steps:
            raise PlannerValidationError("Query plan does not contain any execution steps.")

        for idx, step in enumerate(plan.steps):
            # 1. Verify entity-operation compatibility
            if step.operation == "aggregate":
                if not step.aggregation_func:
                    raise PlannerValidationError(
                        f"Step {idx}: operation is 'aggregate' but no 'aggregation_func' was defined."
                    )
                if not step.aggregation_target:
                    raise PlannerValidationError(
                        f"Step {idx}: operation is 'aggregate' but no 'aggregation_target' column was defined."
                    )
                
                # Signals aggregate target is usually 'value', rca is 'confidence_score'
                if step.entity == "signals" and step.aggregation_target != "value":
                    raise PlannerValidationError(
                        f"Step {idx}: signals aggregation target must be 'value', got '{step.aggregation_target}'."
                    )

                entity_fields = cls.VALID_FIELDS.get(step.entity)
                if entity_fields and step.aggregation_target not in entity_fields:
                    raise PlannerValidationError(
                        f"Step {idx}: aggregation target '{step.aggregation_target}' is not a valid column for {step.entity}."
                    )
            else:
                # fetch and count should not have aggregation parameters defined
                if step.aggregation_func is not None:
                    raise PlannerValidationError(
                        f"Step {idx}: operation is '{step.operation}' but 'aggregation_func' was provided: {step.aggregation_func}."
                    )
                if step.aggregation_target is not None:
                    raise PlannerValidationError(
                        f"Step {idx}: operation is '{step.operation}' but 'aggregation_target' was provided: {step.aggregation_target}."
                    )

            # 2. Check filters validation and guard against SQL injection in query parameters
            for f in step.filters:
                val_str = str(f.value)
                if cls.SQL_INJECTION_RE.search(val_str):
                    raise PlannerValidationError(
                        f"Step {idx}: Potential SQL Injection characters detected in filter value: '{val_str}'"
                    )

                # Validate operator-specific type requirements
                if f.operator == "in" and not isinstance(f.value, (list, tuple)):
                    raise PlannerValidationError(
                        f"Step {idx}: Filter operator 'in' requires a list or tuple of values, got {type(f.value).__name__}."
                    )
                if f.operator == "like" and not isinstance(f.value, str):
                    raise PlannerValidationError(
                        f"Step {idx}: Filter operator 'like' requires a string value, got {type(f.value).__name__}."
                    )

                # Validate fields against allowed entity fields
                entity_fields = cls.VALID_FIELDS.get(step.entity)
                if entity_fields and f.field not in entity_fields:
                    raise PlannerValidationError(
                        f"Step {idx}: Invalid {step.entity} filter field '{f.field}'."
                    )


# --- 4. Prompt Templates ---
PLANNER_SYSTEM_PROMPT = """
You are an expert automotive database Query Planner.
Your job is to translate natural language user questions about vehicles and telemetry logs into structured JSON Query Plans.

**STRICT RULES**:
1. You MUST NEVER generate SQL scripts or queries. You ONLY generate JSON structures matching the QueryPlan schema.
2. The user has absolute reference to the following database tables:
   - `vehicles`: id (UUID), vin (String), make (String), model (String), year (Integer)
   - `signals`: id (UUID), vehicle_id (UUID), name (String - sensor name), value (Double), timestamp (DateTime)
   - `signal_metadata`: id (UUID), name (String), unit (String), data_type (String)
   - `fault_codes`: id (UUID), vehicle_id (UUID), code (String - DTC e.g. P0300), status (String - active/historic), timestamp (DateTime)
   - `uploads`: id (UUID), vehicle_id (UUID), filename (String), status (String)
   - `reports`: id (UUID), vehicle_id (UUID), title (String), summary (Text), content (JSONB)
   - `rca_results`: id (UUID), vehicle_id (UUID), fault_code_id (UUID), root_cause (Text), confidence_score (Double)

3. Relative Time Conversion:
   - Use the current time provided below to map relative terms ("yesterday", "last hour", "since last week") into absolute ISO-8601 UTC datetimes.
   - Example: If current time is 2026-06-18T12:00:00Z, "yesterday" should use filters with timestamp >= 2026-06-17T00:00:00Z and timestamp < 2026-06-18T00:00:00Z.

4. Provide a step-by-step query step sequence. If answering a query requires pulling a vehicle first, make Step 1 fetch vehicle by VIN, and Step 2 query signals or faults.

Current Server Time: {current_time}
"""

PLANNER_USER_PROMPT = "Question: {question}"


# --- 5. Query Planner Service ---
class QueryPlannerService:
    """
    Planner service that calls Ollama using structured output wrappers
    to convert user questions into validated JSON Query Plans.
    """
    def __init__(self, model_name: str = "llama3:8b", base_url: str = "http://localhost:11434"):
        self.model_name = model_name
        self.base_url = base_url

    async def plan(self, question: str, current_time: Optional[datetime] = None) -> QueryPlan:
        """
        Converts natural language input into a structured, validated QueryPlan.
        """
        if not question or not question.strip():
            raise PlannerValidationError("Question cannot be empty.")

        # Default current time to UTC now
        if not current_time:
            current_time = datetime.now(timezone.utc)
        elif current_time.tzinfo is None:
            current_time = current_time.replace(tzinfo=timezone.utc)

        # 1. Initialize LangChain Ollama client
        try:
            llm = ChatOllama(
                model=self.model_name,
                base_url=self.base_url,
                temperature=0.0
            )
            structured_llm = llm.with_structured_output(QueryPlan)
        except Exception as e:
            logger.error("Failed to initialize Ollama LLM: %s", str(e))
            raise PlannerValidationError(f"Query planner model initialization failed: {str(e)}") from e

        # 2. Render Prompt
        prompt = ChatPromptTemplate.from_messages([
            SystemMessagePromptTemplate.from_template(PLANNER_SYSTEM_PROMPT),
            HumanMessagePromptTemplate.from_template(PLANNER_USER_PROMPT)
        ])
        
        formatted_messages = prompt.format_messages(
            current_time=current_time.isoformat(),
            question=question
        )

        try:
            logger.info("Calling query planner LLM model %s for question: '%s'", self.model_name, question)
            
            # Invoke LLM
            plan_output = await structured_llm.ainvoke(formatted_messages)
            
            # Handle dictionary vs Pydantic model response
            if isinstance(plan_output, dict):
                plan = QueryPlan(**plan_output)
            else:
                plan = plan_output

            # 3. Validate completed plan
            QueryPlanValidator.validate(plan)
            logger.info("Successfully generated and validated QueryPlan for question.")
            return plan

        except PlannerValidationError:
            raise
        except Exception as e:
            logger.error("LLM Query Planner invocation failed: %s", str(e))
            raise PlannerValidationError(f"Failed to generate query plan: {str(e)}") from e
