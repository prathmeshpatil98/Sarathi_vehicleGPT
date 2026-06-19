import time
import logging
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    """
    HTTP Middleware to calculate request duration and log the status code,
    attaching duration headers to the responses.
    """
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        
        try:
            response = await call_next(request)
        except Exception as e:
            logger.error("Exception captured during middleware request execution: %s", str(e))
            raise
            
        process_time = time.time() - start_time
        logger.info(
            "HTTP %s %s - Status: %d - Time: %.4fs",
            request.method,
            request.url.path,
            response.status_code,
            process_time
        )
        
        # Append diagnostic headers
        response.headers["X-Process-Time"] = f"{process_time:.4f}s"
        return response
