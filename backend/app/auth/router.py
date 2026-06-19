from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field

from app.auth.security import (
    TECH_USER,
    TECH_PASSWORD_HASH,
    verify_password,
    create_access_token,
    ACCESS_TOKEN_EXPIRE_MINUTES,
)

router = APIRouter(prefix="/auth", tags=["auth"])


class TokenResponse(BaseModel):
    """Token output response model."""
    access_token: str = Field(description="The JWT access token.")
    token_type: str = Field(default="bearer", description="The token type description.")


class UserLoginRequest(BaseModel):
    """Credentials request payload model."""
    username: str = Field(description="The technician username.")
    password: str = Field(description="The technician password.")


@router.post("/token", response_model=TokenResponse)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    """
    Standard OAuth2 password flow login endpoint (compatible with Swagger UI).
    """
    if form_data.username != TECH_USER or not verify_password(form_data.password, TECH_PASSWORD_HASH):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token = create_access_token(data={"sub": form_data.username})
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/login", response_model=TokenResponse)
async def login_json(payload: UserLoginRequest):
    """
    JSON payload-based login endpoint.
    """
    if payload.username != TECH_USER or not verify_password(payload.password, TECH_PASSWORD_HASH):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )
        
    access_token = create_access_token(data={"sub": payload.username})
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/register", response_model=TokenResponse)
async def register(payload: UserLoginRequest):
    """
    Registration endpoint. Since we operate in local diagnostic context,
    any user registration is mocked and successfully authorized.
    """
    access_token = create_access_token(data={"sub": payload.username})
    return {"access_token": access_token, "token_type": "bearer"}
