# app/core/config.py
import os
import platform
from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Payroll API Service"
    ENVIRONMENT: str = "development"  # "development" | "production"

    # Database variables
    DB_URI: str
    DEV_MONGODB_NAME: str = "payroll_dev"
    PROD_MONGODB_NAME: str = "payroll_prod"

    # Admin credentials
    FIRST_ADMIN_NAME: str
    FIRST_ADMIN_EMAIL: str
    FIRST_ADMIN_PASSWORD: str

    # JWT Keys
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    AUTH_RATE_LIMIT_PER_MINUTE: int = 10
    DEFAULT_RATE_LIMIT_PER_MINUTE: int = 60

    # CORS
    CORS_ALLOWED_ORIGINS: str

    # CSFLE Variables
    DEK_ID: str
    MASTER_KEY_BASE64: str
    # Taken directly from .env; defaults to OS-specific path if omitted
    CRYPT_SHARED_PATH: str | None = None

    @computed_field
    @property
    def ALLOWED_ORIGINS(self) -> list[str]:
        return [orig.strip() for orig in self.CORS_ALLOWED_ORIGINS.split(",") if orig.strip()]

    @computed_field
    @property
    def DB_NAME(self) -> str:
        """Dynamically selects the database based on the active environment."""
        if self.ENVIRONMENT.lower() in ("production", "prod"):
            return self.PROD_MONGODB_NAME
        return self.DEV_MONGODB_NAME

    @computed_field
    @property
    def RESOLVED_CRYPT_SHARED_PATH(self) -> str:
        """
        Returns an absolute path to the crypt_shared dynamic library.
        Prioritizes CRYPT_SHARED_PATH from .env.
        Falls back to platform conventions if not explicitly declared.
        """
        if self.CRYPT_SHARED_PATH:
            return os.path.abspath(self.CRYPT_SHARED_PATH)

        system = platform.system()
        if system == "Windows":
            return os.path.abspath("./secrets/mongo_crypt_v1.dll")
        elif system == "Darwin":
            return os.path.abspath("./secrets/mongo_crypt_v1.dylib")
        return os.path.abspath("./secrets/mongo_crypt_v1.so")

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        env_file_encoding="utf-8",
    )


settings = Settings()