from typing import Any, Dict, List, Optional
from uuid import UUID
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func

from app.models.signal import Signal
from app.models.signal_metadata import SignalMetadata
from app.models.upload import Upload
from app.ingestion.exceptions import StorageError


class StorageService:
    """
    Handles bulk, high-performance database insertions and updates for
    the ingestion pipeline.
    """

    @staticmethod
    async def bulk_store_signals(
        session: AsyncSession, 
        vehicle_id: UUID, 
        normalized_signals: List[Dict[str, Any]],
        chunk_size: int = 5000
    ) -> None:
        """
        Inserts thousands of telemetry signal readings in chunked batches.
        """
        if not normalized_signals:
            return

        try:
            # Map normalized logs to database schema dictionaries
            db_records = [
                {
                    "vehicle_id": vehicle_id,
                    "name": item["name"],
                    "value": item["value"],
                    "timestamp": item["timestamp"]
                }
                for item in normalized_signals
            ]

            # Batch execute to avoid exceeding query parameter limits in PostgreSQL
            for i in range(0, len(db_records), chunk_size):
                chunk = db_records[i : i + chunk_size]
                stmt = pg_insert(Signal).values(chunk)
                await session.execute(stmt)
                
            # Note: We rely on the caller's transaction context to commit

        except Exception as e:
            raise StorageError(f"Database bulk insert of signals failed: {str(e)}") from e

    @staticmethod
    async def bulk_store_signal_metadata(
        session: AsyncSession, 
        signal_definitions: List[Dict[str, Any]],
        chunk_size: int = 2000
    ) -> None:
        """
        Inserts signal definitions into the metadata database.
        Uses UPSERT (on conflict update) matching against the unique signal name.
        """
        if not signal_definitions:
            return

        try:
            for i in range(0, len(signal_definitions), chunk_size):
                chunk = signal_definitions[i : i + chunk_size]
                
                # Setup PG-specific upsert statement
                stmt = pg_insert(SignalMetadata).values(chunk)
                upsert_stmt = stmt.on_conflict_do_update(
                    index_elements=["name"],
                    set_={
                        "unit": stmt.excluded.unit,
                        "data_type": stmt.excluded.data_type,
                        "description": stmt.excluded.description,
                        "updated_at": func.now()
                    }
                )
                await session.execute(upsert_stmt)

        except Exception as e:
            raise StorageError(f"Database upsert of signal metadata failed: {str(e)}") from e

    @staticmethod
    async def update_upload_status(
        session: AsyncSession, 
        upload_id: UUID, 
        status: str, 
        error_message: Optional[str] = None
    ) -> None:
        """
        Updates the processing state and optional error diagnostics of an Upload record.
        """
        try:
            upload = await session.get(Upload, upload_id)
            if not upload:
                raise StorageError(f"Upload record '{upload_id}' not found.")

            upload.status = status
            if error_message:
                upload.error_message = error_message
            
            session.add(upload)
            await session.flush()

        except Exception as e:
            if isinstance(e, StorageError):
                raise
            raise StorageError(f"Failed to update upload record '{upload_id}' status: {str(e)}") from e
