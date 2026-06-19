import logging
import sys
from typing import Dict, Any

# Enterprise logging levels and configuration mapping
LOGGING_CONFIG: Dict[str, Any] = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "standard": {
            "format": "%(asctime)s [%(levelname)s] %(name)s (%(filename)s:%(lineno)d) - %(message)s",
            "datefmt": "%Y-%m-%dT%H:%M:%S%z",
        },
        "json": {
            "format": '{"timestamp": "%(asctime)s", "level": "%(levelname)s", "logger": "%(name)s", "file": "%(filename)s", "line": %(lineno)d, "message": "%(message)s"}',
            "datefmt": "%Y-%m-%dT%H:%M:%S%z",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "standard",
            "stream": sys.stdout,
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
    "loggers": {
        "sqlalchemy.engine": {
            "handlers": ["console"],
            "level": "WARNING",  # Set to INFO to log sql statements
            "propagate": False,
        },
        "alembic": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
    },
}

def setup_logging(level: str = "INFO", json_format: bool = False) -> None:
    """Initialize logging configuration for the enterprise application."""
    import logging.config
    
    config = LOGGING_CONFIG.copy()
    config["root"]["level"] = level
    
    if json_format:
        config["handlers"]["console"]["formatter"] = "json"
        
    logging.config.dictConfig(config)
    
    logger = logging.getLogger(__name__)
    logger.info("Logging configured with level %s (JSON formatting: %s)", level, json_format)
