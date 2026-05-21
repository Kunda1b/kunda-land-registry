from pydantic import field_validator, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List, Optional

from services.backend.core.versioning import CURRENT_API_VERSION

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        case_sensitive=True,
        env_file=".env",
        extra="ignore",
    )

    PROJECT_NAME: str = "Gambian Land Registry API"
    API_VERSION: str = CURRENT_API_VERSION["version"]
    API_VERSION_LABEL: str = CURRENT_API_VERSION["label"]
    API_VERSION_STR: str = f"/api/{CURRENT_API_VERSION['label']}"
    API_V1_STR: str = f"/api/{CURRENT_API_VERSION['label']}"
    SECRET_KEY: SecretStr = SecretStr("CHANGE_ME_IN_PRODUCTION")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Database
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/land_registry"
    DATABASE_CONNECT_TIMEOUT_SECONDS: int = 5

    # HTTP
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]
    ENVIRONMENT: str = "development"
    DEV_PASSWORD: str = "password"
    CORS_ALLOW_ALL_ORIGINS: bool = False

    # S3 Storage
    S3_BUCKET: Optional[str] = None
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_REGION: str = "us-east-1"

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value):
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("SECRET_KEY", mode="after")
    @classmethod
    def enforce_strong_secret(cls, value: SecretStr, info) -> SecretStr:
        if value.get_secret_value() in ("CHANGE_ME_IN_PRODUCTION", "supersecretkey", ""):
            if info.data.get("ENVIRONMENT") == "production":
                raise ValueError(
                    "SECRET_KEY must be a strong secret in production. "
                    "Set it via the SECRET_KEY environment variable."
                )
            import warnings
            warnings.warn(
                "SECRET_KEY is set to a known default. Set a strong secret via the SECRET_KEY "
                "environment variable before deploying to production.",
                stacklevel=2,
            )
        return value

    @property
    def ASYNC_DATABASE_URL(self) -> str:
        return self.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")

settings = Settings()
