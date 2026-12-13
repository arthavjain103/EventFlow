"""
Application Configuration

Environment variables and settings using Pydantic BaseSettings.
"""
from pydantic import field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://eventflow:eventflow_dev_password@127.0.0.1:5433/eventflow_db"

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def _normalize_database_url(cls, value: object) -> object:
        # Render (and Heroku/Supabase) hand out URLs like
        # postgresql://user:pass@host/db — without the +asyncpg driver
        # SQLAlchemy's async engine cannot connect and every DB-backed
        # endpoint 500s. Normalise the scheme to the asyncpg dialect.
        if isinstance(value, str):
            for prefix in ("postgresql://", "postgres://"):
                if value.startswith(prefix):
                    return "postgresql+asyncpg://" + value[len(prefix):]
        return value
    
    # JWT
    JWT_SECRET_KEY: str = "your-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # Argon2
    ARGON2_TIME_COST: int = 3
    ARGON2_MEMORY_COST: int = 65536
    ARGON2_PARALLELISM: int = 4
    
    # Application
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173,https://frontend-olive-mu-48.vercel.app"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
