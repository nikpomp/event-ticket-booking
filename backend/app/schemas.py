"""Pydantic request/response schemas."""
from datetime import datetime, timezone
from decimal import Decimal
from typing import Annotated

from fastapi import Path
from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StrictInt,
    StringConstraints,
    field_validator,
    model_validator,
)


def _no_null_character(value: str) -> str:
    if "\x00" in value:
        raise ValueError("must not contain a null character")
    return value


# PostgreSQL cannot store null characters in text.
Text = Annotated[str, StringConstraints(strip_whitespace=True), AfterValidator(_no_null_character)]

MAX_INT = 2**31 - 1  # largest value a PostgreSQL integer column holds
RowId = Annotated[int, Path(ge=1, le=MAX_INT)]


class RegisterIn(BaseModel):
    name: Text = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    role: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---- events ---------------------------------------------------------------

Money = Annotated[
    Decimal,
    Field(ge=0, max_digits=10, decimal_places=2),
    AfterValidator(lambda d: d.quantize(Decimal("0.01"))),
]


def _as_utc(value: datetime) -> datetime:
    """Treat naive datetimes as UTC and normalise everything to UTC."""
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    try:
        return value.astimezone(timezone.utc)
    except OverflowError:
        raise ValueError("date is out of range") from None


class _EventFields(BaseModel):
    @field_validator("code", check_fields=False)
    @classmethod
    def _upper_code(cls, value):
        return value.upper() if value is not None else value

    @field_validator("category", check_fields=False)
    @classmethod
    def _lower_category(cls, value):
        return value.lower() if value is not None else value

    @field_validator("starts_at", check_fields=False)
    @classmethod
    def _utc(cls, value):
        return _as_utc(value) if value is not None else value


class EventCreate(_EventFields):
    code: Text = Field(min_length=1, max_length=32)
    name: Text = Field(min_length=1, max_length=200)
    venue: Text = Field(min_length=1, max_length=200)
    category: Text = Field(min_length=1, max_length=50)
    starts_at: datetime
    price: Money
    seats_available: int = Field(ge=0, le=MAX_INT)


class EventUpdate(_EventFields):
    """All fields optional: only supplied fields change."""

    code: Text | None = Field(default=None, min_length=1, max_length=32)
    name: Text | None = Field(default=None, min_length=1, max_length=200)
    venue: Text | None = Field(default=None, min_length=1, max_length=200)
    category: Text | None = Field(default=None, min_length=1, max_length=50)
    starts_at: datetime | None = None
    price: Money | None = None
    seats_available: int | None = Field(default=None, ge=0, le=MAX_INT)


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    venue: str
    category: str
    starts_at: datetime
    price: Decimal
    seats_available: int


class AddSeatsIn(BaseModel):
    seats: StrictInt = Field(gt=0, le=1_000_000)


# ---- bookings -------------------------------------------------------------

class BookIn(BaseModel):
    tickets: StrictInt = Field(ge=1)


class EventSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    venue: str
    category: str
    starts_at: datetime


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: int
    tickets: int
    total_price: Decimal
    booked_at: datetime
    status: str
    cancelled_at: datetime | None
    can_cancel: bool
    event: EventSummary


class EventSearchParams(BaseModel):
    """Query-string filters for GET /api/events/search. All are optional and combined with AND."""

    name: Text | None = Field(default=None, max_length=200)
    venue: Text | None = Field(default=None, max_length=200)
    category: Text | None = Field(default=None, max_length=50)
    date_from: datetime | None = None
    date_to: datetime | None = None
    min_price: Decimal | None = Field(default=None, ge=0, max_digits=10)
    max_price: Decimal | None = Field(default=None, ge=0, max_digits=10)

    @field_validator("name", "venue", "category", mode="before")
    @classmethod
    def _blank_to_none(cls, value):
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value

    @field_validator("date_from", "date_to")
    @classmethod
    def _utc(cls, value):
        return _as_utc(value) if value is not None else value

    @model_validator(mode="after")
    def _ranges_are_ordered(self):
        if self.min_price is not None and self.max_price is not None and self.min_price > self.max_price:
            raise ValueError("min_price must not be greater than max_price")
        if self.date_from is not None and self.date_to is not None and self.date_from > self.date_to:
            raise ValueError("date_from must not be after date_to")
        return self
