import pytest
from datetime import timedelta
from fastapi import HTTPException
from app.core.security import create_access_token, decode_token, verify_password, get_password_hash

def test_hash_not_plaintext():
    assert get_password_hash("secret") != "secret"

def test_verify_correct():
    assert verify_password("secret", get_password_hash("secret")) is True

def test_verify_wrong():
    assert verify_password("wrong", get_password_hash("secret")) is False

def test_token_roundtrip():
    token = create_access_token("test@example.com", role="analyst")
    payload = decode_token(token)
    assert payload["sub"] == "test@example.com"
    assert payload["role"] == "analyst"

def test_expired_token_raises():
    token = create_access_token("x@x.com", expires_delta=timedelta(seconds=-1))
    with pytest.raises(HTTPException) as exc:
        decode_token(token)
    assert exc.value.status_code == 401

def test_invalid_token_raises():
    with pytest.raises(HTTPException):
        decode_token("not.a.jwt")
