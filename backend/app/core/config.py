"""Application settings loaded from environment variables."""

from functools import lru_cache
import json
from typing import Annotated, Any

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application configuration for database, JWT, CORS, and optional admin seed."""

    APP_NAME: str = "Event Ticket Booking System"
    DATABASE_URL: str = "sqlite:///./event_booking.db"
    JWT_SECRET_KEY: str = "dev-secret-change-me"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    CORS_ORIGINS: Annotated[list[str], NoDecode] = ["http://localhost:5173"]
    ADMIN_EMAIL: str = ""
    ADMIN_PASSWORD: str = ""
    ADMIN_FULL_NAME: str = "System Admin"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def _parse_cors_origins(cls, value: Any) -> list[str]:
        """Normalize comma-separated or JSON-encoded CORS origin strings."""
        if value is None:
            return []

        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            if stripped.startswith("["):
                try:
                    parsed = json.loads(stripped)
                except json.JSONDecodeError as exc:
                    raise ValueError(
                        "CORS_ORIGINS must be a valid JSON array or comma-separated URLs."
                    ) from exc
                if not isinstance(parsed, list):
                    raise ValueError(
                        "CORS_ORIGINS JSON value must be a list of origin strings."
                    )
                raw_items = parsed
            else:
                raw_items = stripped.split(",")
        elif isinstance(value, (list, tuple, set)):
            raw_items = list(value)
        else:
            raise ValueError(
                "CORS_ORIGINS must be a list of origins or a comma-separated string."
            )

        normalized: list[str] = []
        for item in raw_items:
            if not isinstance(item, str):
                raise ValueError("Each CORS origin must be a string.")
            origin = item.strip().rstrip("/")
            if origin and origin not in normalized:
                normalized.append(origin)
        return normalized


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
