from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.vehicle import Vehicle
from app.repositories.base import SQLAlchemyRepository


class VehicleRepository(SQLAlchemyRepository[Vehicle]):
    """
    Repository layer for managing Vehicle entities.
    Inherits generic CRUD operations and implements vehicle-specific lookups.
    """
    def __init__(self, session: AsyncSession):
        super().__init__(Vehicle, session)

    async def get_by_vin(self, vin: str) -> Optional[Vehicle]:
        """
        Fetch a vehicle by its unique Vehicle Identification Number (VIN).
        """
        stmt = select(Vehicle).where(Vehicle.vin == vin)
        result = await self.session.execute(stmt)
        return result.scalars().first()
