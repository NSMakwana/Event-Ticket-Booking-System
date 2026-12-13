"""Authentication request and response DTO schemas."""

from datetime import datetime, timezone
from typing import Annotated, Any

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    EmailStr,
    Field,
    PlainSerializer,
    field_validator,
)

from app.models.types import UserRole

from app.schemas.common import NormalizedEmail, TrimmedStr, UTCDateTimeStr

class RegisterRequest(BaseModel):
    """Request payload for `POST /api/auth/register`."""

    model_config = ConfigDict(extra="forbid")

    email: NormalizedEmail
    full_name: TrimmedStr = Field(min_length=1, max_length=120)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def _reject_whitespace_only_password(cls, value: str) -> str:
        """Reject passwords composed exclusively of whitespace characters."""
        if not value.strip():
            raise ValueError("Password must contain non-whitespace characters.")
        return value


class UserSummary(BaseModel):
    """Minimal public user representation nested in booking responses."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str


class UserResponse(BaseModel):
    """Public user representation omitting sensitive password fields."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role: UserRole
    created_at: UTCDateTimeStr


class LoginRequest(BaseModel):
    """Request payload for `POST /api/auth/login`."""

    model_config = ConfigDict(extra="forbid")

    email: NormalizedEmail
    password: str = Field(min_length=1)


class TokenResponse(BaseModel):
    """Response payload for `POST /api/auth/login`."""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse
