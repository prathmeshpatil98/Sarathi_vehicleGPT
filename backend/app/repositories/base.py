from typing import Generic, TypeVar, List, Optional, Any, Sequence, Dict, Union
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.base import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    """
    Abstract base repository defining required interface for all storage repositories.
    """
    async def get(self, id: Any) -> Optional[ModelType]:
        raise NotImplementedError

    async def list(self, skip: int = 0, limit: int = 100) -> Sequence[ModelType]:
        raise NotImplementedError

    async def create(self, obj_in: Union[Dict[str, Any], ModelType]) -> ModelType:
        raise NotImplementedError

    async def update(self, db_obj: ModelType, obj_in: Union[Dict[str, Any], ModelType]) -> ModelType:
        raise NotImplementedError

    async def delete(self, id: Any) -> Optional[ModelType]:
        raise NotImplementedError


class SQLAlchemyRepository(BaseRepository[ModelType]):
    """
    SQLAlchemy-specific repository implementation of BaseRepository.
    Provides generic async database access operations.
    """
    def __init__(self, model: type[ModelType], session: AsyncSession):
        self.model = model
        self.session = session

    async def get(self, id: Any) -> Optional[ModelType]:
        """Fetch a single record by its primary key ID."""
        return await self.session.get(self.model, id)

    async def list(self, skip: int = 0, limit: int = 100) -> Sequence[ModelType]:
        """Fetch a list of records with offset pagination."""
        stmt = select(self.model).offset(skip).limit(limit)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def create(self, obj_in: Union[Dict[str, Any], ModelType]) -> ModelType:
        """Insert a new record into the database."""
        if isinstance(obj_in, self.model):
            db_obj = obj_in
        else:
            db_obj = self.model(**obj_in)
        self.session.add(db_obj)
        await self.session.flush()  # Flushes changes to obtain auto-generated IDs
        return db_obj

    async def update(self, db_obj: ModelType, obj_in: Union[Dict[str, Any], ModelType]) -> ModelType:
        """Update an existing database record."""
        if isinstance(obj_in, dict):
            update_data = obj_in
        else:
            # Safely fetch columns to avoid modifying internal attributes or relationships
            update_data = {c.name: getattr(obj_in, c.name) for c in obj_in.__table__.columns if hasattr(obj_in, c.name)}

        for field, value in update_data.items():
            if hasattr(db_obj, field) and field != "id":
                setattr(db_obj, field, value)

        self.session.add(db_obj)
        await self.session.flush()
        return db_obj

    async def delete(self, id: Any) -> Optional[ModelType]:
        """Delete a record by ID."""
        db_obj = await self.get(id)
        if db_obj:
            await self.session.delete(db_obj)
            await self.session.flush()
        return db_obj
