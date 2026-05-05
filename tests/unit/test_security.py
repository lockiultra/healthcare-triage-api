"""Unit tests for password hashing and JWT helpers."""

import time
from uuid import uuid4

import pytest

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_hash_and_verify_password_roundtrip() -> None:
    plain = "Str0ng!Pass"
    hashed = hash_password(plain)
    assert hashed != plain
    assert verify_password(plain, hashed) is True
    assert verify_password("wrong", hashed) is False


def test_access_token_roundtrip() -> None:
    user_id = uuid4()
    token = create_access_token(user_id, "patient")
    payload = decode_token(token)
    assert payload["sub"] == str(user_id)
    assert payload["role"] == "patient"
    assert payload["type"] == "access"
    assert payload["exp"] > int(time.time())


def test_refresh_token_has_correct_type() -> None:
    token = create_refresh_token(uuid4(), "doctor")
    payload = decode_token(token)
    assert payload["type"] == "refresh"
    assert payload["role"] == "doctor"


def test_decode_invalid_token_raises() -> None:
    with pytest.raises(ValueError):
        decode_token("not-a-real-token")
