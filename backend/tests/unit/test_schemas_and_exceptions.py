"""Isolated unit tests for strict request schemas and domain exceptions."""

from decimal import Decimal

import pytest
from pydantic import BaseModel, ValidationError

from app.core.exceptions import (
    ConflictError,
    DomainError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    ValidationBusinessError,
)
from app.schemas.auth import LoginRequest, RegisterRequest
from app.schemas.common import PosStrictInt
from app.schemas.event import (
    AddSeatsRequest,
    EventCreateRequest,
    EventSearchParams,
)


class StrictIntPayload(BaseModel):
    value: PosStrictInt


@pytest.mark.parametrize("value", [True, 1.0, 1.5, "1", 0, -1])
def test_pos_strict_int_rejects_non_integer_values_and_values_below_one(value):
    with pytest.raises(ValidationError):
        StrictIntPayload(value=value)


@pytest.mark.parametrize("value", [True, 1.0, 1.5, "1", -1])
def test_add_seats_schema_rejects_strict_integer_violations(value):
    with pytest.raises(ValidationError):
        AddSeatsRequest(seats=value)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("seats_available", True),
        ("seats_available", 1.0),
        ("seats_available", "10"),
        ("seats_available", -1),
        ("ticket_price", True),
        ("ticket_price", 10.999),
        ("ticket_price", -1),
        ("ticket_price", "not-money"),
        ("category", "festival"),
    ],
)
def test_event_create_schema_rejects_strict_seats_price_and_category(field, value):
    payload = {
        "event_code": "EVT-UNIT",
        "name": "Unit Event",
        "venue": "Unit Hall",
        "category": "concert",
        "date_time": "2027-01-10T18:00:00Z",
        "ticket_price": 25.50,
        "seats_available": 100,
    }
    payload[field] = value

    with pytest.raises(ValidationError):
        EventCreateRequest.model_validate(payload)


def test_event_create_schema_rejects_naive_datetime_and_extra_fields():
    base_payload = {
        "event_code": "EVT-UNIT",
        "name": "Unit Event",
        "venue": "Unit Hall",
        "category": "concert",
        "date_time": "2027-01-10T18:00:00",
        "ticket_price": 25.50,
        "seats_available": 100,
    }

    with pytest.raises(ValidationError):
        EventCreateRequest.model_validate(base_payload)

    base_payload["date_time"] = "2027-01-10T18:00:00Z"
    base_payload["unexpected"] = "field"
    with pytest.raises(ValidationError):
        EventCreateRequest.model_validate(base_payload)


@pytest.mark.parametrize(
    ("exc", "status_code"),
    [
        (ConflictError("conflict", error_code="CONFLICT"), 409),
        (UnauthorizedError("unauthorized", error_code="UNAUTHORIZED"), 401),
        (ForbiddenError("forbidden", error_code="FORBIDDEN"), 403),
        (NotFoundError("missing", error_code="NOT_FOUND"), 404),
        (ValidationBusinessError("invalid", error_code="INVALID"), 400),
        (DomainError("error", error_code="ERROR", status_code=418), 418),
    ],
)
def test_domain_exceptions_preserve_message_code_and_status(exc, status_code):
    assert exc.status_code == status_code
    assert exc.error_code
    assert exc.message


@pytest.mark.parametrize(
    ("payload"),
    [
        {
            "email": "invalid",
            "full_name": "Valid User",
            "password": "StrongPassword123!",
        },
        {
            "email": "valid@example.com",
            "full_name": "   ",
            "password": "StrongPassword123!",
        },
        {
            "email": "valid@example.com",
            "full_name": "Valid User",
            "password": "abc123",
        },
        {
            "email": "valid@example.com",
            "full_name": "Valid User",
            "password": "        ",
        },
        {
            "email": "valid@example.com",
            "full_name": "Valid User",
            "password": "StrongPassword123!",
            "role": "admin",
        },
    ],
)
def test_register_request_rejects_invalid_auth_fields(payload):
    with pytest.raises(ValidationError):
        RegisterRequest.model_validate(payload)


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "invalid", "password": "StrongPassword123!"},
        {"email": "valid@example.com", "password": ""},
        {
            "email": "valid@example.com",
            "password": "StrongPassword123!",
            "unexpected": True,
        },
    ],
)
def test_login_request_rejects_invalid_auth_fields(payload):
    with pytest.raises(ValidationError):
        LoginRequest.model_validate(payload)


@pytest.mark.parametrize(
    "payload",
    [
        {"start_date": "2027-01-20T00:00:00Z", "end_date": "2027-01-10T00:00:00Z"},
        {"min_price": Decimal("100"), "max_price": Decimal("50")},
        {"start_date": "2027-01-10T18:00:00"},
        {"end_date": "2027-01-20T18:00:00"},
        {"category": "festival"},
        {"min_price": Decimal("-1")},
        {"max_price": Decimal("-5")},
    ],
)
def test_event_search_params_rejects_invalid_ranges_naive_dates_and_category(payload):
    with pytest.raises(ValidationError):
        EventSearchParams.model_validate(payload)


def test_event_search_params_accepts_inclusive_bounds_and_normalized_decimal_values():
    params = EventSearchParams.model_validate(
        {
            "name": "Jazz",
            "venue": "Hall",
            "category": "concert",
            "start_date": "2027-01-10T23:30:00+05:30",
            "end_date": "2027-01-12T23:30:00+05:30",
            "min_price": Decimal("20.00"),
            "max_price": Decimal("80.00"),
        }
    )

    assert params.category.value == "concert"
    assert params.start_date is not None
    assert params.end_date is not None
    assert params.start_date.tzinfo is not None
    assert params.end_date.tzinfo is not None
    assert params.start_date <= params.end_date
    assert params.min_price == Decimal("20.00")
    assert params.max_price == Decimal("80.00")
