"""Unit tests for Pydantic schema validation."""

import pytest
from pydantic import ValidationError

from app.schemas.auth import RegisterRequest
from app.schemas.doctor import AvailabilitySlot


def test_register_request_requires_strong_password() -> None:
    with pytest.raises(ValidationError):
        RegisterRequest(email="a@b.com", password="short", full_name="X")


def test_availability_slot_rejects_inverted_times() -> None:
    with pytest.raises(ValidationError):
        AvailabilitySlot(weekday=1, start_time="18:00", end_time="09:00")


def test_availability_slot_accepts_valid_times() -> None:
    slot = AvailabilitySlot(weekday=1, start_time="09:00", end_time="18:00")
    assert slot.slot_duration_minutes == 30
