from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    """Enterprise application settings using Pydantic."""
    
    # Database Configuration
    # Fallback to postgresql+asyncpg for async operations
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/sarathi",
        description="Async database connection URL"
    )
    
    # Application Config
    ENV: str = Field(default="development", description="Application runtime environment")
    LOG_LEVEL: str = Field(default="INFO", description="Logging output level")
    LOG_JSON: bool = Field(default=False, description="Format logs in structured JSON format")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
