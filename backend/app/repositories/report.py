from uuid import UUID
from typing import Sequence
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.report import Report
from app.repositories.base import SQLAlchemyRepository


class ReportRepository(SQLAlchemyRepository[Report]):
    """
    Repository layer for managing generated vehicle health Reports.
    """
    def __init__(self, session: AsyncSession):
        super().__init__(Report, session)

    async def get_by_vehicle(self, vehicle_id: UUID) -> Sequence[Report]:
        """
        Get all diagnostic reports for a specific vehicle, ordered newest first.
        """
        stmt = select(Report).where(Report.vehicle_id == vehicle_id).order_by(Report.created_at.desc())
        result = await self.session.execute(stmt)
        return result.scalars().all()
