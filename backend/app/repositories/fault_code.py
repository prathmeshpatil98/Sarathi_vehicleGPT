from uuid import UUID
from typing import Sequence, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.fault_code import FaultCode
from app.repositories.base import SQLAlchemyRepository


class FaultCodeRepository(SQLAlchemyRepository[FaultCode]):
    """
    Repository layer for managing FaultCode entities (DTCs).
    """
    def __init__(self, session: AsyncSession):
        super().__init__(FaultCode, session)

    async def get_by_vehicle(
        self, vehicle_id: UUID, active_only: bool = False, skip: int = 0, limit: int = 100
    ) -> Sequence[FaultCode]:
        """
        Retrieve Diagnostic Trouble Codes for a specific vehicle.
        Can optionally filter for only 'active' status codes.
        """
        stmt = select(FaultCode).where(FaultCode.vehicle_id == vehicle_id)
        if active_only:
            stmt = stmt.where(FaultCode.status == "active")
        
        stmt = stmt.order_by(FaultCode.timestamp.desc()).offset(skip).limit(limit)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_vehicle_and_code(self, vehicle_id: UUID, code: str) -> Optional[FaultCode]:
        """
        Retrieve a specific DTC code registered for a vehicle.
        """
        stmt = select(FaultCode).where(FaultCode.vehicle_id == vehicle_id, FaultCode.code == code)
        result = await self.session.execute(stmt)
        return result.scalars().first()
