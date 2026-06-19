import logging
from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.middleware.logging import LoggingMiddleware
from app.api.v1.router import api_router

# Configure application logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)

# Initialize FastAPI application
app = FastAPI(
    title="Sarathi VehicleGPT API",
    description="Enterprise Multi-Agent Vehicle Diagnostics, Data Ingestion, and RAG Knowledge Base API",
    version="1.0.0"
)

# CORS configuration for cross-origin frontend interactions
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# Request logging middleware
app.add_middleware(LoggingMiddleware)

# Register global validation and exception handlers
register_exception_handlers(app)

# Include v1 API routes prefixed with /api/v1
app.include_router(api_router, prefix="/api/v1")


@app.get("/", tags=["health"], status_code=status.HTTP_200_OK)
async def health_check():
    """
    Root endpoint serving basic health check details.
    """
    return {
        "status": "healthy",
        "service": "sarathi-vehiclegpt-backend",
        "version": "1.0.0",
        "environment": settings.ENV
    }
