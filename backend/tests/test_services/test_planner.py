import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from pydantic import ValidationError

from app.agents.planner import (
    FilterCondition,
    QueryStep,
    QueryPlan,
    QueryPlanValidator,
    QueryPlannerService,
    PlannerValidationError,
)


def test_valid_query_plan_schema() -> None:
    """Verifies that a valid query plan schema validates successfully."""
    plan = QueryPlan(
        original_question="What is the average speed of vehicle A?",
        steps=[
            QueryStep(
                entity="signals",
                operation="aggregate",
                filters=[
                    FilterCondition(field="vehicle_id", operator="eq", value="a-123"),
                    FilterCondition(field="name", operator="eq", value="Vehicle_Speed")
                ],
                aggregation_func="avg",
                aggregation_target="value"
            )
        ],
        explanation="Calculate the average Vehicle_Speed signal for vehicle A."
    )
    
    assert plan.original_question == "What is the average speed of vehicle A?"
    assert len(plan.steps) == 1
    assert plan.steps[0].entity == "signals"
    assert plan.steps[0].operation == "aggregate"
    assert plan.steps[0].aggregation_func == "avg"
    assert plan.steps[0].aggregation_target == "value"
    
    # Assert validation passes
    QueryPlanValidator.validate(plan)


def test_empty_steps_validation_error() -> None:
    """Verifies validation fails if the plan contains no execution steps."""
    plan = QueryPlan(
        original_question="Empty query",
        steps=[],
        explanation="No steps."
    )
    with pytest.raises(PlannerValidationError, match="does not contain any execution steps"):
        QueryPlanValidator.validate(plan)


def test_missing_aggregation_target_error() -> None:
    """Verifies validation fails when aggregation function or target is missing for aggregate operations."""
    # Missing aggregation func
    plan_no_func = QueryPlan(
        original_question="Average speed",
        steps=[
            QueryStep(
                entity="signals",
                operation="aggregate",
                aggregation_target="value"
            )
        ],
        explanation="Invalid."
    )
    with pytest.raises(PlannerValidationError, match="no 'aggregation_func' was defined"):
        QueryPlanValidator.validate(plan_no_func)

    # Missing aggregation target
    plan_no_target = QueryPlan(
        original_question="Average speed",
        steps=[
            QueryStep(
                entity="signals",
                operation="aggregate",
                aggregation_func="avg"
            )
        ],
        explanation="Invalid."
    )
    with pytest.raises(PlannerValidationError, match="no 'aggregation_target' column was defined"):
        QueryPlanValidator.validate(plan_no_target)


def test_invalid_signals_aggregation_target() -> None:
    """Verifies that aggregating signals on a column other than 'value' fails validation."""
    plan = QueryPlan(
        original_question="Average speed",
        steps=[
            QueryStep(
                entity="signals",
                operation="aggregate",
                aggregation_func="avg",
                aggregation_target="timestamp"  # invalid target for signals
            )
        ],
        explanation="Invalid."
    )
    with pytest.raises(PlannerValidationError, match="signals aggregation target must be 'value'"):
        QueryPlanValidator.validate(plan)


def test_invalid_filter_column_name() -> None:
    """Verifies that Pydantic regex flags invalid column filter names (e.g. containing SQL characters)."""
    with pytest.raises(ValidationError):
        FilterCondition(field="name; DROP TABLE signals; --", operator="eq", value="speed")


def test_sql_injection_in_filter_values() -> None:
    """Verifies that QueryPlanValidator detects and blocks potential SQL injection keywords in values."""
    plan = QueryPlan(
        original_question="Find vehicle A",
        steps=[
            QueryStep(
                entity="vehicles",
                operation="fetch",
                filters=[
                    FilterCondition(field="vin", operator="eq", value="1234 OR 1=1")
                ]
            )
        ],
        explanation="Malicious query."
    )
    with pytest.raises(PlannerValidationError, match="SQL Injection characters detected"):
        QueryPlanValidator.validate(plan)

    plan_union = QueryPlan(
        original_question="Find vehicle B",
        steps=[
            QueryStep(
                entity="vehicles",
                operation="fetch",
                filters=[
                    FilterCondition(field="vin", operator="eq", value="' UNION SELECT username, password FROM users --")
                ]
            )
        ],
        explanation="Malicious query 2."
    )
    with pytest.raises(PlannerValidationError, match="SQL Injection characters detected"):
        QueryPlanValidator.validate(plan_union)


def test_fetch_or_count_with_aggregation_fails() -> None:
    """Verifies validation fails if aggregation attributes are defined on fetch or count operations."""
    plan_fetch = QueryPlan(
        original_question="Fetch with aggregation",
        steps=[
            QueryStep(
                entity="vehicles",
                operation="fetch",
                aggregation_func="avg"
            )
        ],
        explanation="Invalid fetch."
    )
    with pytest.raises(PlannerValidationError, match="but 'aggregation_func' was provided"):
        QueryPlanValidator.validate(plan_fetch)

    plan_count = QueryPlan(
        original_question="Count with aggregation",
        steps=[
            QueryStep(
                entity="vehicles",
                operation="count",
                aggregation_target="vin"
            )
        ],
        explanation="Invalid count."
    )
    with pytest.raises(PlannerValidationError, match="but 'aggregation_target' was provided"):
        QueryPlanValidator.validate(plan_count)


def test_invalid_aggregation_target_for_entity() -> None:
    """Verifies that an aggregation target must be a valid column for that entity."""
    plan = QueryPlan(
        original_question="Aggregate invalid column",
        steps=[
            QueryStep(
                entity="vehicles",
                operation="aggregate",
                aggregation_func="avg",
                aggregation_target="invalid_col"
            )
        ],
        explanation="Invalid aggregation target."
    )
    with pytest.raises(PlannerValidationError, match="aggregation target 'invalid_col' is not a valid column"):
        QueryPlanValidator.validate(plan)


def test_in_operator_requires_list() -> None:
    """Verifies that the 'in' operator requires a list or tuple value."""
    plan = QueryPlan(
        original_question="In operator with string",
        steps=[
            QueryStep(
                entity="vehicles",
                operation="fetch",
                filters=[
                    FilterCondition(field="vin", operator="in", value="string-not-list")
                ]
            )
        ],
        explanation="Invalid in operator."
    )
    with pytest.raises(PlannerValidationError, match="Filter operator 'in' requires a list or tuple"):
        QueryPlanValidator.validate(plan)


def test_like_operator_requires_string() -> None:
    """Verifies that the 'like' operator requires a string value."""
    plan = QueryPlan(
        original_question="Like operator with integer",
        steps=[
            QueryStep(
                entity="vehicles",
                operation="fetch",
                filters=[
                    FilterCondition(field="vin", operator="like", value=12345)
                ]
            )
        ],
        explanation="Invalid like operator."
    )
    with pytest.raises(PlannerValidationError, match="Filter operator 'like' requires a string value"):
        QueryPlanValidator.validate(plan)


def test_remaining_entities_field_validation() -> None:
    """Verifies field validation for signal_metadata, uploads, reports, and rca_results."""
    # Invalid upload field
    plan_upload = QueryPlan(
        original_question="Get uploads",
        steps=[
            QueryStep(
                entity="uploads",
                operation="fetch",
                filters=[
                    FilterCondition(field="invalid_upload_col", operator="eq", value="val")
                ]
            )
        ],
        explanation="Invalid upload filter."
    )
    with pytest.raises(PlannerValidationError, match="Invalid uploads filter field"):
        QueryPlanValidator.validate(plan_upload)

    # Invalid report field
    plan_report = QueryPlan(
        original_question="Get reports",
        steps=[
            QueryStep(
                entity="reports",
                operation="fetch",
                filters=[
                    FilterCondition(field="invalid_report_col", operator="eq", value="val")
                ]
            )
        ],
        explanation="Invalid report filter."
    )
    with pytest.raises(PlannerValidationError, match="Invalid reports filter field"):
        QueryPlanValidator.validate(plan_report)

    # Invalid rca_results field
    plan_rca = QueryPlan(
        original_question="Get RCA",
        steps=[
            QueryStep(
                entity="rca_results",
                operation="fetch",
                filters=[
                    FilterCondition(field="invalid_rca_col", operator="eq", value="val")
                ]
            )
        ],
        explanation="Invalid rca_results filter."
    )
    with pytest.raises(PlannerValidationError, match="Invalid rca_results filter field"):
        QueryPlanValidator.validate(plan_rca)

    # Invalid signal_metadata field
    plan_metadata = QueryPlan(
        original_question="Get metadata",
        steps=[
            QueryStep(
                entity="signal_metadata",
                operation="fetch",
                filters=[
                    FilterCondition(field="invalid_meta_col", operator="eq", value="val")
                ]
            )
        ],
        explanation="Invalid signal_metadata filter."
    )
    with pytest.raises(PlannerValidationError, match="Invalid signal_metadata filter field"):
        QueryPlanValidator.validate(plan_metadata)


@pytest.mark.asyncio
async def test_planner_service_success() -> None:
    """Tests the PlannerService pipeline under a mock LLM return wrapper."""
    mock_plan_dict = {
        "original_question": "Find make Honda",
        "steps": [
            {
                "entity": "vehicles",
                "operation": "fetch",
                "filters": [
                    {"field": "make", "operator": "eq", "value": "Honda"}
                ],
                "limit": 10
            }
        ],
        "explanation": "Search vehicles with make equal to Honda."
    }

    # Setup langchain mocks
    mock_llm_instance = MagicMock()
    mock_llm_instance.ainvoke = AsyncMock(return_value=mock_plan_dict)

    with patch("app.agents.planner.ChatOllama") as mock_ollama_cls:
        # Mock with_structured_output chain returning mock llm instance
        mock_ollama_instance = MagicMock()
        mock_ollama_instance.with_structured_output.return_value = mock_llm_instance
        mock_ollama_cls.return_value = mock_ollama_instance

        service = QueryPlannerService()
        result = await service.plan("Find make Honda")
        
        assert isinstance(result, QueryPlan)
        assert result.original_question == "Find make Honda"
        assert len(result.steps) == 1
        assert result.steps[0].entity == "vehicles"
        assert result.steps[0].filters[0].field == "make"
        assert result.steps[0].filters[0].value == "Honda"
        
        # Verify Ollama was invoked
        mock_ollama_instance.with_structured_output.assert_called_once_with(QueryPlan)
        mock_llm_instance.ainvoke.assert_called_once()
