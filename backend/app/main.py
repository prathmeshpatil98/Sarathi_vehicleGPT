import logging
import os
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse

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


async def pull_model_task(ollama_url: str, model_name: str):
    """
    Dedicated client session task to perform the model pull request.
    """
    import httpx
    logger.info("Starting background pull for Ollama model '%s'...", model_name)
    try:
        async with httpx.AsyncClient(timeout=None) as client:
            resp = await client.post(f"{ollama_url}/api/pull", json={"name": model_name})
            if resp.status_code == 200:
                logger.info("Successfully pulled model '%s' to Ollama.", model_name)
            else:
                logger.warning("Ollama returned status %d while pulling '%s'.", resp.status_code, model_name)
    except Exception as e:
        logger.error("Exception occurred while pulling model '%s': %s", model_name, str(e))


async def auto_pull_ollama_models():
    """
    Asynchronously queries Ollama registry, pre-pulling llama3:8b and nomic-embed-text
    in the background if they do not exist. Prevents cold-start request blocks.
    """
    import httpx
    ollama_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    logger.info("Checking Ollama model availability at %s...", ollama_url)
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(f"{ollama_url}/api/tags")
            if resp.status_code == 200:
                tags = resp.json().get("models", [])
                pulled_models = [m["name"] for m in tags]
                
                required_models = [
                    os.getenv("OLLAMA_MODEL", "llama3:8b"),
                    os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
                ]
                
                for model in required_models:
                    if not any(model in m_name or m_name in model for m_name in pulled_models):
                        logger.info("Ollama model '%s' not found. Initiating background pull...", model)
                        # Fire-and-forget background pull request with its own client session
                        asyncio.create_task(pull_model_task(ollama_url, model))
                    else:
                        logger.info("Ollama model '%s' is already pulled.", model)
            else:
                logger.warning("Ollama tags endpoint returned status %d. Fallback active.", resp.status_code)
    except Exception as e:
        logger.info("Ollama service not running or unreachable: %s. Using local adaptive heuristics fallback.", str(e))


@asynccontextmanager
async def lifespan(app: FastAPI):
    asyncio.create_task(auto_pull_ollama_models())
    yield


# Initialize FastAPI application
app = FastAPI(
    title="Sarathi VehicleGPT API",
    description="Enterprise Multi-Agent Vehicle Diagnostics, Data Ingestion, and RAG Knowledge Base API",
    version="1.0.0",
    lifespan=lifespan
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



@app.get("/health", tags=["health"], status_code=status.HTTP_200_OK)
async def health_check():
    """
    Health check endpoint serving basic details.
    """
    return {
        "status": "healthy",
        "service": "sarathi-vehiclegpt-backend",
        "version": "1.0.0",
        "environment": settings.ENV
    }


# Serve React Frontend static files from frontend/dist
frontend_dist = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist"))
# Fallback check for Docker context structure where WORKDIR is /app
if not os.path.exists(frontend_dist):
    frontend_dist = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend", "dist"))


@app.exception_handler(404)
async def custom_404_handler(request, exc):
    if not request.url.path.startswith("/api/"):
        index_path = os.path.join(frontend_dist, "index.html")
        if os.path.exists(index_path):
            return FileResponse(index_path)
    return JSONResponse(status_code=404, content={"detail": "Not Found"})


if os.path.exists(frontend_dist):
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
