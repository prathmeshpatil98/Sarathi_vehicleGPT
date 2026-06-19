import os
from datetime import datetime, timezone, timedelta
from typing import Optional
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

import logging
from app.core.config import settings

# Default technician configuration credentials
TECH_USER = os.getenv("TECH_USER", "technician")
# Hashed value of 'sarathi2026'
TECH_PASSWORD_HASH = os.getenv(
    "TECH_PASSWORD_HASH", 
    "$2b$12$7TFldHNUk0GMY6r3nmC8CeesM8JDqoelCuP26RaVByHAEmp8YDnHq"
)

logger = logging.getLogger(__name__)

JWT_SECRET = os.getenv("JWT_SECRET", "sarathi-super-secret-key-2026")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

# Check for weak JWT configuration in production environment
if settings.ENV == "production" and JWT_SECRET == "sarathi-super-secret-key-2026":
    logger.warning(
        "CRITICAL SECURITY WARNING: JWT_SECRET is using the default fallback key in a production "
        "environment! Please set the 'JWT_SECRET' environment variable immediately."
    )

import bcrypt
security_bearer = HTTPBearer()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies that the plain password matches the hashed password."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception:
        return False


def get_password_hash(password: str) -> str:
    """Hashes a plain text password."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Creates a JWT access token containing the provided payload."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": int(expire.timestamp())})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security_bearer)) -> str:
    """FastAPI dependency to authorize requests by extracting and validating the JWT token."""
    token = credentials.credentials
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
        return username
    except jwt.PyJWTError:
        raise credentials_exception
