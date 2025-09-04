from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """The settings for the application."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # App
    DEBUG: bool = False

    # Logfire
    LOGFIRE_TOKEN: str | None = None

    # MongoDB Settings
    MONGODB_URL: str = "mongodb://localhost:27017"
    MONGODB_DATABASE: str = "behemoth_fastapi"

    # REDIS (optional; when not provided, rate limiter will be disabled)
    REDIS_BROKER_URL: str | None = None

    # JWT
    JWT_SECRET_KEY: str
    JWT_EXPIRE_MINUTES: int = 60
    JWT_ALGORITHM: str = "HS256"


@lru_cache
def get_settings():
    """This function returns the settings obj for the application."""
    return Settings()
