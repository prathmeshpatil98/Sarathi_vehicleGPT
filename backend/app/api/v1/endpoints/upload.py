import logging
from uuid import UUID
from datetime import datetime
from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, UploadFile, File, Form, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_async_session
from app.auth.security import get_current_user
from app.services.ingestion import IngestionService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/upload", tags=["upload"])


@router.post("/dbc", status_code=status.HTTP_201_CREATED)
async def upload_dbc(
    file: UploadFile = File(..., description="The DBC network configuration file."),
    db: AsyncSession = Depends(get_async_session),
    current_user: str = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Uploads and processes a DBC signal definitions file to register signals in database.
    Requires JWT authorization.
    """
    logger.info("Technician %s uploading DBC file: %s", current_user, file.filename)
    
    # Validate file size (limit to 10MB to prevent Out-Of-Memory/DoS)
    MAX_DBC_SIZE = 10 * 1024 * 1024
    file.file.seek(0, 2)
    file_size = file.file.tell()
    file.file.seek(0)
    if file_size > MAX_DBC_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"DBC file size exceeds limit of 10MB (got {file_size / 1024 / 1024:.2f}MB)"
        )

    # Read file stream
    content = await file.read()
    
    # Convert bytes to file-like object
    from io import BytesIO
    file_stream = BytesIO(content)
    
    service = IngestionService(db)
    try:
        result = await service.ingest_dbc(
            filename=file.filename,
            file_size=file_size,
            file_stream=file_stream
        )
        return result
    except Exception as e:
        logger.error("DBC upload parsing failed: %s", str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"DBC Ingestion failed: {str(e)}"
        )


@router.post("/telemetry", status_code=status.HTTP_201_CREATED)
async def upload_telemetry(
    vehicle_id: UUID = Form(..., description="Target vehicle ID."),
    file: UploadFile = File(..., description="The telemetry log file (CSV, JSON, Excel, ASC, BLF)."),
    dbc_file: Optional[UploadFile] = File(None, description="Optional DBC decode file for raw log formats."),
    log_start_time: Optional[str] = Form(None, description="ISO-8601 log start time."),
    db: AsyncSession = Depends(get_async_session),
    current_user: str = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Uploads and parses a vehicle telemetry log file, mapping values and saving signals to database.
    Requires JWT authorization.
    """
    logger.info("Technician %s uploading telemetry for vehicle: %s", current_user, vehicle_id)
    
    # Parse start time if present
    parsed_start_time = None
    if log_start_time:
        try:
            parsed_start_time = datetime.fromisoformat(log_start_time.replace("Z", "+00:00"))
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="log_start_time must be a valid ISO-8601 string."
            )

    # Validate file size (limit to 50MB to prevent Out-Of-Memory/DoS)
    MAX_TELEMETRY_SIZE = 50 * 1024 * 1024
    file.file.seek(0, 2)
    file_size = file.file.tell()
    file.file.seek(0)
    if file_size > MAX_TELEMETRY_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Telemetry file size exceeds limit of 50MB (got {file_size / 1024 / 1024:.2f}MB)"
        )

    # Read telemetry file stream
    content = await file.read()
    
    from io import BytesIO
    file_stream = BytesIO(content)
    
    # Read DBC file stream if present
    dbc_stream = None
    if dbc_file:
        dbc_content = await dbc_file.read()
        dbc_stream = BytesIO(dbc_content)
        
    service = IngestionService(db)
    try:
        result = await service.ingest_telemetry(
            vehicle_id=vehicle_id,
            filename=file.filename,
            file_size=file_size,
            file_stream=file_stream,
            dbc_file_stream=dbc_stream,
            log_start_time=parsed_start_time
        )
        return result
    except Exception as e:
        logger.error("Telemetry upload ingestion failed: %s", str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Telemetry Ingestion failed: {str(e)}"
        )
