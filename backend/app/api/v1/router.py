from fastapi import APIRouter
from app.auth.router import router as auth_router
from app.api.v1.endpoints.upload import router as upload_router
from app.api.v1.endpoints.process import router as process_router
from app.api.v1.endpoints.query import router as query_router
from app.api.v1.endpoints.chat import router as chat_router
from app.api.v1.endpoints.report import router as report_router

api_router = APIRouter()

# Include sub-routers
api_router.include_router(auth_router)
api_router.include_router(upload_router)
api_router.include_router(process_router)
api_router.include_router(query_router)
api_router.include_router(chat_router)
api_router.include_router(report_router)
