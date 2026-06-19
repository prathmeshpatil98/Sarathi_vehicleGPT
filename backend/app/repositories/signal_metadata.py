from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.signal_metadata import SignalMetadata
from app.repositories.base import SQLAlchemyRepository


class SignalMetadataRepository(SQLAlchemyRepository[SignalMetadata]):
    """
    Repository layer for managing SignalMetadata entities.
    """
    def __init__(self, session: AsyncSession):
        super().__init__(SignalMetadata, session)

    async def get_by_name(self, name: str) -> Optional[SignalMetadata]:
        """
        Fetch signal metadata specifications by the unique signal name.
        """
        stmt = select(SignalMetadata).where(SignalMetadata.name == name)
        result = await self.session.execute(stmt)
        return result.scalars().first()
