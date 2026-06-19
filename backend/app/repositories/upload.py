from uuid import UUID
from typing import Sequence
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.upload import Upload
from app.repositories.base import SQLAlchemyRepository


class UploadRepository(SQLAlchemyRepository[Upload]):
    """
    Repository layer for managing Upload records.
    """
    def __init__(self, session: AsyncSession):
        super().__init__(Upload, session)

    async def get_by_vehicle(self, vehicle_id: UUID) -> Sequence[Upload]:
        """
        Get all uploads linked to a specific vehicle, ordered by upload date.
        """
        stmt = select(Upload).where(Upload.vehicle_id == vehicle_id).order_by(Upload.created_at.desc())
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_status(self, status: str) -> Sequence[Upload]:
        """
        Get all uploads matching a processing status (e.g., 'pending', 'processing', 'failed').
        """
        stmt = select(Upload).where(Upload.status == status).order_by(Upload.created_at.desc())
        result = await self.session.execute(stmt)
        return result.scalars().all()
