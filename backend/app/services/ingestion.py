import logging
from typing import Any, Dict, Union, BinaryIO, Optional
from uuid import UUID
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.ingestion import (
    FileValidator,
    NormalizerService,
    MetadataExtractor,
    StorageService,
    ValidationError,
    ParserError,
    NormalizationError,
    StorageError,
)
from app.ingestion.parsers.csv_parser import CSVParser
from app.ingestion.parsers.json_parser import JSONParser
from app.ingestion.parsers.excel_parser import ExcelParser
from app.ingestion.parsers.dbc_parser import DBCParser
from app.ingestion.parsers.can_log_parser import CanLogParser
from app.models.upload import Upload
from app.models.vehicle import Vehicle

logger = logging.getLogger(__name__)


class IngestionService:
    """
    Orchestrates file validation, parsing, normalization, metadata extraction,
    and bulk storage services into a cohesive, transactional pipeline.
    """

    def __init__(self, db_session: AsyncSession):
        self.session = db_session

    async def ingest_dbc(
        self, 
        filename: str, 
        file_size: int, 
        file_stream: BinaryIO
    ) -> Dict[str, Any]:
        """
        Orchestrates DBC signal database definition uploads and metadata ingestion.
        Registers signals in the database's SignalMetadata schema.
        """
        logger.info("Starting DBC network configuration ingestion for file: %s", filename)
        
        # 1. Validation
        try:
            FileValidator.validate_metadata(filename, file_size)
            FileValidator.validate_content_signature(filename, file_stream)
        except ValidationError as e:
            logger.warning("DBC pre-validation failed: %s", str(e))
            raise

        # 2. Register Upload record in DB
        upload_record = Upload(
            filename=filename,
            file_path=f"uploads/dbc/{filename}",
            file_size=file_size,
            status="processing"
        )
        self.session.add(upload_record)
        await self.session.flush()

        try:
            # 3. Parse DBC contents
            parser = DBCParser()
            definitions = parser.parse(file_stream)
            
            # 4. Extract Summary Details
            summary = MetadataExtractor.extract_dbc_summary(definitions)
            logger.info(
                "DBC parsing complete. Extracted %d signals with %d unique units.", 
                summary["total_signals"], len(summary["unique_units"])
            )

            # 5. Bulk Store to database (UPSERT)
            await StorageService.bulk_store_signal_metadata(self.session, definitions)

            # 6. Update Upload record status
            await StorageService.update_upload_status(
                self.session, 
                upload_record.id, 
                status="completed"
            )

            # 7. Commit changes
            await self.session.commit()
            logger.info("Successfully completed DBC database ingestion (ID: %s)", upload_record.id)

            return {
                "upload_id": upload_record.id,
                "status": "completed",
                "total_signals": summary["total_signals"],
                "unique_units": summary["unique_units"]
            }

        except Exception as e:
            logger.error("DBC ingestion failed for %s. Rolling back. Error: %s", filename, str(e))
            await self.session.rollback()
            
            # Record failure in database under a separate error-handling transaction
            try:
                async with AsyncSession(self.session.bind, expire_on_commit=False) as err_session:
                    await StorageService.update_upload_status(
                        err_session, 
                        upload_record.id, 
                        status="failed", 
                        error_message=str(e)
                    )
                    await err_session.commit()
            except Exception as inner_err:
                logger.error("Failed to record DBC upload failure in DB: %s", str(inner_err))

            raise

    async def ingest_telemetry(
        self,
        vehicle_id: UUID,
        filename: str,
        file_size: int,
        file_stream: BinaryIO,
        dbc_file_stream: Optional[BinaryIO] = None,
        log_start_time: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Orchestrates telemetry logs ingestion (CSV, JSON, Excel, ASC, BLF).
        Decodes raw formats, normalizes, extracts parameters, and stores logs.
        """
        logger.info("Starting telemetry ingestion for vehicle: %s (File: %s)", vehicle_id, filename)

        # 1. Verify target vehicle exists
        vehicle = await self.session.get(Vehicle, vehicle_id)
        if not vehicle:
            raise ValidationError(f"Target vehicle with ID '{vehicle_id}' does not exist.")

        # 2. Validation
        try:
            FileValidator.validate_metadata(filename, file_size)
            FileValidator.validate_content_signature(filename, file_stream)
        except ValidationError as e:
            logger.warning("Telemetry pre-validation failed: %s", str(e))
            raise

        # 3. Create upload database record
        ext = filename.split(".")[-1].lower() if "." in filename else ""
        upload_record = Upload(
            vehicle_id=vehicle_id,
            filename=filename,
            file_path=f"uploads/telemetry/{vehicle_id}/{filename}",
            file_size=file_size,
            status="processing"
        )
        self.session.add(upload_record)
        await self.session.flush()

        try:
            # 4. Resolve format parser
            if ext == "csv":
                parser = CSVParser()
                raw_records = parser.parse(file_stream)
            elif ext == "json":
                parser = JSONParser()
                raw_records = parser.parse(file_stream)
            elif ext in ("xlsx", "xls"):
                parser = ExcelParser()
                raw_records = parser.parse(file_stream)
            elif ext in ("asc", "blf"):
                parser = CanLogParser()
                
                # Fetch DBC string contents if a decoding DBC file stream is supplied
                dbc_content = None
                if dbc_file_stream:
                    dbc_content = dbc_file_stream.read().decode("ascii", errors="ignore")
                    dbc_file_stream.seek(0)
                
                raw_records = parser.parse(
                    file_stream, 
                    dbc_content=dbc_content, 
                    filename=filename
                )
            else:
                raise ValidationError(f"Invalid extension '{ext}'.")

            # 5. Normalize records
            normalized_signals = NormalizerService.normalize_signals(
                raw_records, 
                log_start_time=log_start_time
            )

            # 6. Extract telemetry metadata
            summary = MetadataExtractor.extract_log_summary(normalized_signals)
            logger.info(
                "Telemetry parsing complete: parsed %d records, start_time: %s, duration: %.2fs",
                summary["total_records"], summary["start_time"], summary["duration_seconds"]
            )

            # 7. Bulk store signals to database
            await StorageService.bulk_store_signals(self.session, vehicle_id, normalized_signals)

            # 8. Update Upload record status to complete
            await StorageService.update_upload_status(
                self.session, 
                upload_record.id, 
                status="completed"
            )

            # 9. Commit transaction
            await self.session.commit()
            logger.info("Successfully completed telemetry ingestion (ID: %s)", upload_record.id)

            return {
                "upload_id": upload_record.id,
                "status": "completed",
                "start_time": summary["start_time"].isoformat() if summary["start_time"] else None,
                "end_time": summary["end_time"].isoformat() if summary["end_time"] else None,
                "duration_seconds": summary["duration_seconds"],
                "total_records": summary["total_records"],
                "unique_signals_count": summary["unique_signal_count"],
                "signal_names": summary["signal_names"]
            }

        except Exception as e:
            logger.error("Telemetry ingestion failed for file %s. Rolling back. Error: %s", filename, str(e))
            await self.session.rollback()
            
            # Update upload status to failed using separate session context
            try:
                async with AsyncSession(self.session.bind, expire_on_commit=False) as err_session:
                    await StorageService.update_upload_status(
                        err_session, 
                        upload_record.id, 
                        status="failed", 
                        error_message=str(e)
                    )
                    await err_session.commit()
            except Exception as inner_err:
                logger.error("Failed to record telemetry upload failure in DB: %s", str(inner_err))

            raise
