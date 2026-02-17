"""Application configuration using Pydantic Settings."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://user:password@localhost:5432/interactionapi",
        description="PostgreSQL connection URL (async driver)",
    )

    # Application
    debug: bool = Field(default=False, description="Enable debug mode")
    app_name: str = Field(default="AI Platform Interaction API", description="Application name")
    app_version: str = Field(default="0.1.0", description="Application version")

    # MinIO
    minio_endpoint: str = Field(
        default="localhost:9000",
        description="MinIO server endpoint (host:port)",
    )
    minio_access_key: str = Field(
        default="minioadmin",
        description="MinIO access key",
    )
    minio_secret_key: str = Field(
        default="minioadmin",
        description="MinIO secret key",
    )
    minio_secure: bool = Field(
        default=False,
        description="Use HTTPS for MinIO connection",
    )


settings = Settings()
