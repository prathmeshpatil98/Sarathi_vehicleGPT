from uuid import UUID
from typing import Sequence, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.rca_result import RCAResult
from app.repositories.base import SQLAlchemyRepository


class RCAResultRepository(SQLAlchemyRepository[RCAResult]):
    """
    Repository layer for managing Root Cause Analysis (RCA) results.
    """
    def __init__(self, session: AsyncSession):
        super().__init__(RCAResult, session)

    async def get_by_vehicle(self, vehicle_id: UUID) -> Sequence[RCAResult]:
        """
        Get all Root Cause Analysis results linked to a vehicle, newest first.
        """
        stmt = select(RCAResult).where(RCAResult.vehicle_id == vehicle_id).order_by(RCAResult.created_at.desc())
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_fault_code(self, fault_code_id: UUID) -> Sequence[RCAResult]:
        """
        Get all Root Cause Analysis results matching a specific fault code instance.
        """
        stmt = select(RCAResult).where(RCAResult.fault_code_id == fault_code_id).order_by(RCAResult.created_at.desc())
        result = await self.session.execute(stmt)
        return result.scalars().all()
