import pytest
from datetime import datetime, timezone
from uuid import UUID, uuid4
from unittest.mock import AsyncMock, MagicMock, patch
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.planner import QueryPlan, QueryStep, FilterCondition
from app.agents.executor import (
    QueryExecutionService,
    QueryExecutionResult,
    QueryExecutionError,
    StepResult,
    serialize_row,
    resolve_value,
)
from app.models.vehicle import Vehicle
from app.models.fault_code import FaultCode
from app.models.signal import Signal


def test_serialize_row() -> None:
    """Tests SQLAlchemy row to dictionary serialization."""
    vehicle_id = uuid4()
    mock_vehicle = MagicMock(spec=Vehicle)
    # Mock __table__.columns
    col_id = MagicMock()
    col_id.name = "id"
    col_vin = MagicMock()
    col_vin.name = "vin"
    col_year = MagicMock()
    col_year.name = "year"
    col_created = MagicMock()
    col_created.name = "created_at"
    
    mock_vehicle.__table__.columns = [col_id, col_vin, col_year, col_created]
    
    # Set attributes
    mock_vehicle.id = vehicle_id
    mock_vehicle.vin = "VIN1234567890"
    mock_vehicle.year = 2024
    created_time = datetime.now(timezone.utc)
    mock_vehicle.created_at = created_time
    
    serialized = serialize_row(mock_vehicle)
    
    assert serialized["id"] == str(vehicle_id)
    assert serialized["vin"] == "VIN1234567890"
    assert serialized["year"] == 2024
    assert serialized["created_at"] == created_time.isoformat()


def test_resolve_value_static() -> None:
    """Tests resolving normal (static) values."""
    results = [
        StepResult(step_index=0, entity="vehicles", operation="fetch", results=[{"id": "uuid-1"}], count=1)
    ]
    
    # Should return original value
    assert resolve_value("test", results) == "test"
    assert resolve_value(123, results) == 123
    assert resolve_value(None, results) is None


def test_resolve_value_dynamic_list() -> None:
    """Tests resolving dynamic step references pointing to lists of results."""
    results = [
        StepResult(step_index=0, entity="vehicles", operation="fetch", results=[{"id": "uuid-1", "vin": "V1"}], count=1)
    ]
    
    resolved_id = resolve_value("$step_0.id", results)
    assert resolved_id == "uuid-1"
    
    resolved_vin = resolve_value("$step_0.vin", results)
    assert resolved_vin == "V1"


def test_resolve_value_dynamic_dict() -> None:
    """Tests resolving dynamic step references pointing to single dict results."""
    results = [
        StepResult(step_index=0, entity="vehicles", operation="fetch", results={"id": "uuid-2", "vin": "V2"}, count=1)
    ]
    
    resolved = resolve_value("$step_0.vin", results)
    assert resolved == "V2"


def test_resolve_value_out_of_bounds() -> None:
    """Tests that referencing a non-existent step raises QueryExecutionError."""
    results = [
        StepResult(step_index=0, entity="vehicles", operation="fetch", results=[{"id": "uuid-1"}], count=1)
    ]
    with pytest.raises(QueryExecutionError, match="index out of bounds"):
        resolve_value("$step_1.id", results)


def test_resolve_value_missing_field() -> None:
    """Tests that referencing a non-existent field raises QueryExecutionError."""
    results = [
        StepResult(step_index=0, entity="vehicles", operation="fetch", results=[{"id": "uuid-1"}], count=1)
    ]
    with pytest.raises(QueryExecutionError, match="Field 'nonexistent' not found"):
        resolve_value("$step_0.nonexistent", results)


@pytest.mark.asyncio
async def test_execute_fetch() -> None:
    """Tests translating and executing a fetch operation query."""
    plan = QueryPlan(
        original_question="Fetch vehicle with VIN V123",
        steps=[
            QueryStep(
                entity="vehicles",
                operation="fetch",
                filters=[
                    FilterCondition(field="vin", operator="eq", value="V123")
                ],
                limit=5
            )
        ],
        explanation="Fetch vehicle V123"
    )

    # Mock Session and query result
    mock_session = AsyncMock(spec=AsyncSession)
    mock_db_res = MagicMock()
    
    # Mock SQLAlchemy model instance
    vehicle_id = uuid4()
    mock_vehicle = MagicMock(spec=Vehicle)
    mock_vehicle.id = vehicle_id
    mock_vehicle.vin = "V123"
    mock_vehicle.make = "Tesla"
    mock_vehicle.model = "Model 3"
    mock_vehicle.year = 2023
    mock_vehicle.__table__.columns = [
        MagicMock(name="id"), MagicMock(name="vin"), 
        MagicMock(name="make"), MagicMock(name="model"), MagicMock(name="year")
    ]
    for c, n in zip(mock_vehicle.__table__.columns, ["id", "vin", "make", "model", "year"]):
        c.name = n

    mock_db_res.scalars.return_value.all.return_value = [mock_vehicle]
    mock_session.execute.return_value = mock_db_res

    service = QueryExecutionService(mock_session)
    exec_res = await service.execute(plan)

    assert exec_res.success is True
    assert len(exec_res.step_results) == 1
    
    step_res = exec_res.step_results[0]
    assert step_res.step_index == 0
    assert step_res.entity == "vehicles"
    assert step_res.operation == "fetch"
    assert len(step_res.results) == 1
    assert step_res.results[0]["vin"] == "V123"
    assert step_res.results[0]["id"] == str(vehicle_id)


@pytest.mark.asyncio
async def test_execute_count() -> None:
    """Tests executing a count operation query."""
    plan = QueryPlan(
        original_question="Count active faults",
        steps=[
            QueryStep(
                entity="fault_codes",
                operation="count",
                filters=[
                    FilterCondition(field="status", operator="eq", value="active")
                ]
            )
        ],
        explanation="Count active fault codes"
    )

    mock_session = AsyncMock(spec=AsyncSession)
    mock_db_res = MagicMock()
    mock_db_res.scalar.return_value = 8
    mock_session.execute.return_value = mock_db_res

    service = QueryExecutionService(mock_session)
    exec_res = await service.execute(plan)

    assert exec_res.success is True
    assert len(exec_res.step_results) == 1
    step_res = exec_res.step_results[0]
    assert step_res.operation == "count"
    assert step_res.results == 8
    assert step_res.count == 1


@pytest.mark.asyncio
async def test_execute_aggregate() -> None:
    """Tests executing an aggregate operation query."""
    plan = QueryPlan(
        original_question="Average engine speed",
        steps=[
            QueryStep(
                entity="signals",
                operation="aggregate",
                filters=[
                    FilterCondition(field="name", operator="eq", value="Engine_Speed")
                ],
                aggregation_func="avg",
                aggregation_target="value"
            )
        ],
        explanation="Compute average speed"
    )

    mock_session = AsyncMock(spec=AsyncSession)
    mock_db_res = MagicMock()
    mock_db_res.scalar.return_value = 2500.5
    mock_session.execute.return_value = mock_db_res

    service = QueryExecutionService(mock_session)
    exec_res = await service.execute(plan)

    assert exec_res.success is True
    assert len(exec_res.step_results) == 1
    step_res = exec_res.step_results[0]
    assert step_res.operation == "aggregate"
    assert step_res.results == 2500.5


@pytest.mark.asyncio
async def test_execute_dynamic_step_referencing() -> None:
    """Tests that dynamic step reference expressions are correctly resolved and evaluated."""
    plan = QueryPlan(
        original_question="Get faults for vehicle with VIN V999",
        steps=[
            QueryStep(
                entity="vehicles",
                operation="fetch",
                filters=[
                    FilterCondition(field="vin", operator="eq", value="V999")
                ]
            ),
            QueryStep(
                entity="fault_codes",
                operation="fetch",
                filters=[
                    FilterCondition(field="vehicle_id", operator="eq", value="$step_0.id")
                ]
            )
        ],
        explanation="Fetch vehicle first then its fault codes"
    )

    mock_session = AsyncMock(spec=AsyncSession)
    
    # Setup vehicle model & result
    v_id = uuid4()
    mock_vehicle = MagicMock(spec=Vehicle)
    mock_vehicle.id = v_id
    mock_vehicle.vin = "V999"
    mock_vehicle.__table__.columns = [MagicMock(name="id"), MagicMock(name="vin")]
    mock_vehicle.__table__.columns[0].name = "id"
    mock_vehicle.__table__.columns[1].name = "vin"

    # Setup fault codes result
    mock_fault = MagicMock(spec=FaultCode)
    mock_fault.id = uuid4()
    mock_fault.vehicle_id = v_id
    mock_fault.code = "P0300"
    mock_fault.__table__.columns = [MagicMock(name="id"), MagicMock(name="vehicle_id"), MagicMock(name="code")]
    mock_fault.__table__.columns[0].name = "id"
    mock_fault.__table__.columns[1].name = "vehicle_id"
    mock_fault.__table__.columns[2].name = "code"

    # Mock execute sequences
    res_veh = MagicMock()
    res_veh.scalars.return_value.all.return_value = [mock_vehicle]
    
    res_fault = MagicMock()
    res_fault.scalars.return_value.all.return_value = [mock_fault]
    
    mock_session.execute.side_effect = [res_veh, res_fault]

    service = QueryExecutionService(mock_session)
    exec_res = await service.execute(plan)

    assert exec_res.success is True
    assert len(exec_res.step_results) == 2
    
    # Step 0 resolved
    assert exec_res.step_results[0].results[0]["id"] == str(v_id)
    
    # Step 1 resolved correctly using the vehicle_id string
    assert exec_res.step_results[1].results[0]["vehicle_id"] == str(v_id)
    assert exec_res.step_results[1].results[0]["code"] == "P0300"


@pytest.mark.asyncio
async def test_execute_failure_graceful() -> None:
    """Tests that errors occurring during execution are caught and wrapped gracefully."""
    plan = QueryPlan(
        original_question="Fetch vehicle with error",
        steps=[
            QueryStep(
                entity="vehicles",
                operation="fetch",
                filters=[]
            )
        ],
        explanation="Query causing DB error"
    )

    mock_session = AsyncMock(spec=AsyncSession)
    mock_session.execute.side_effect = RuntimeError("Database connection lost.")

    service = QueryExecutionService(mock_session)
    exec_res = await service.execute(plan)

    assert exec_res.success is False
    assert len(exec_res.step_results) == 0
    assert len(exec_res.errors) == 1
    assert "Database connection lost" in exec_res.errors[0]
