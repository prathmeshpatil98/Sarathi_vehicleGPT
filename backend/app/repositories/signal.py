from uuid import UUID
from typing import Sequence
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.signal import Signal
from app.repositories.base import SQLAlchemyRepository


class SignalRepository(SQLAlchemyRepository[Signal]):
    """
    Repository layer for managing Signal (telemetry time-series) entities.
    """
    def __init__(self, session: AsyncSession):
        super().__init__(Signal, session)

    async def get_by_vehicle(self, vehicle_id: UUID, skip: int = 0, limit: int = 100) -> Sequence[Signal]:
        """
        Retrieve telemetry signals for a specific vehicle, ordered chronologically descending.
        """
        stmt = (
            select(Signal)
            .where(Signal.vehicle_id == vehicle_id)
            .order_by(Signal.timestamp.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_vehicle_and_name(
        self, vehicle_id: UUID, name: str, skip: int = 0, limit: int = 100
    ) -> Sequence[Signal]:
        """
        Retrieve telemetry signal readings for a specific vehicle and signal name.
        Optimized by the composite index on (vehicle_id, name, timestamp DESC).
        """
        stmt = (
            select(Signal)
            .where(Signal.vehicle_id == vehicle_id, Signal.name == name)
            .order_by(Signal.timestamp.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()
