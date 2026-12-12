"""Unit tests for core security, database setup, and custom SQLAlchemy types."""

from datetime import datetime, timedelta, timezone

import jwt
import pytest
from sqlalchemy import text
from sqlalchemy.dialects import sqlite

from app.core.config import get_settings
from app.core.database import create_engine_for_url
from app.core.exceptions import UnauthorizedError
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.models.types import UTCDateTime


def test_hash_and_verify_password_matches_and_rejects_wrong_password():
    """hash_password generates a salted digest that verify_password checks accurately."""
    plain = "StrongPassword123!"
    digest = hash_password(plain)

    assert digest != plain
    assert verify_password(plain, digest) is True
    assert verify_password("WrongPassword999!", digest) is False


def test_create_and_decode_access_token_uses_injected_clock():
    """create_access_token encodes deterministic iat/exp claims readable by decode_access_token."""
    settings = get_settings()
    fixed_now = datetime.now(timezone.utc).replace(microsecond=0)

    token = create_access_token(
        user_id=42,
        email="alice@example.com",
        role="user",
        now=fixed_now,
    )
    claims = decode_access_token(token)

    assert claims["sub"] == "42"
    assert claims["email"] == "alice@example.com"
    assert claims["role"] == "user"
    assert claims["iat"] == int(fixed_now.timestamp())
    expected_exp = fixed_now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    assert claims["exp"] == int(expected_exp.timestamp())


def test_decode_access_token_rejects_token_missing_sub_claim():
    """decode_access_token rejects a validly signed JWT lacking the `sub` claim."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {
            "email": "alice@example.com",
            "role": "user",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=15)).timestamp()),
        },
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )

    with pytest.raises(UnauthorizedError) as exc_info:
        decode_access_token(token)

    assert exc_info.value.error_code == "UNAUTHORIZED"
    assert exc_info.value.status_code == 401


def test_utc_datetime_normalizes_naive_and_offset_datetimes():
    """UTCDateTime binds as UTC and hydrates naive SQLite reads with timezone.utc."""
    col_type = UTCDateTime()
    dialect = sqlite.dialect()
    ist = timezone(timedelta(hours=5, minutes=30))

    assert col_type.process_bind_param(None, dialect) is None
    assert col_type.process_result_value(None, dialect) is None

    bound_from_offset = col_type.process_bind_param(
        datetime(2027, 1, 10, 23, 30, 0, tzinfo=ist), dialect
    )
    assert bound_from_offset == datetime(2027, 1, 10, 18, 0, 0, tzinfo=timezone.utc)

    bound_from_naive = col_type.process_bind_param(
        datetime(2027, 1, 10, 18, 0, 0), dialect
    )
    assert bound_from_naive == datetime(2027, 1, 10, 18, 0, 0, tzinfo=timezone.utc)

    hydrated_from_naive = col_type.process_result_value(
        datetime(2027, 1, 10, 18, 0, 0), dialect
    )
    assert hydrated_from_naive == datetime(2027, 1, 10, 18, 0, 0, tzinfo=timezone.utc)
    assert hydrated_from_naive.tzinfo is timezone.utc


def test_sqlite_engine_enables_foreign_keys_pragma(tmp_path):
    """create_engine_for_url enables SQLite PRAGMA foreign_keys=ON per connection."""
    db_file = tmp_path / "pragma_check.db"
    engine = create_engine_for_url(f"sqlite:///{db_file}")
    try:
        with engine.connect() as conn:
            fk_status = conn.execute(text("PRAGMA foreign_keys")).scalar_one()
        assert fk_status == 1
    finally:
        engine.dispose()


def test_decode_access_token_rejects_expired_and_invalid_signature_tokens():
    settings = get_settings()
    now = datetime.now(timezone.utc)

    expired = jwt.encode(
        {
            "sub": "42",
            "email": "alice@example.com",
            "role": "user",
            "iat": int((now - timedelta(minutes=20)).timestamp()),
            "exp": int((now - timedelta(seconds=1)).timestamp()),
        },
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    invalid_signature = jwt.encode(
        {
            "sub": "42",
            "email": "alice@example.com",
            "role": "user",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=15)).timestamp()),
        },
        "a-different-secret-key-at-least-32-bytes",
        algorithm=settings.JWT_ALGORITHM,
    )

    for token in (expired, invalid_signature):
        with pytest.raises(UnauthorizedError) as exc_info:
            decode_access_token(token)
        assert exc_info.value.error_code == "UNAUTHORIZED"
        assert exc_info.value.status_code == 401


def test_utc_datetime_preserves_utc_and_normalizes_aware_offsets():
    col_type = UTCDateTime()
    dialect = sqlite.dialect()
    utc_value = datetime(2027, 1, 10, 18, 0, tzinfo=timezone.utc)
    offset_value = datetime(
        2027,
        1,
        10,
        23,
        30,
        tzinfo=timezone(timedelta(hours=5, minutes=30)),
    )

    assert col_type.process_bind_param(utc_value, dialect) == utc_value
    assert col_type.process_bind_param(offset_value, dialect) == utc_value
    assert col_type.process_result_value(utc_value, dialect) == utc_value

    hydrated_offset = col_type.process_result_value(offset_value, dialect)
    assert hydrated_offset == utc_value
    assert hydrated_offset.tzinfo is timezone.utc
