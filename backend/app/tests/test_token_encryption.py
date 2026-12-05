import pytest
from cryptography.fernet import Fernet

from app.core.config import settings
from app.core.token_encryption import (
    encrypt_access_token,
    decrypt_access_token,
)


def test_encrypt_decrypt_round_trip(monkeypatch):
    key = Fernet.generate_key().decode()
    monkeypatch.setattr(settings, "UPSTOX_TOKEN_ENCRYPTION_KEY", key)

    token = "test-access-token"
    encrypted = encrypt_access_token(token)

    assert encrypted != token
    assert decrypt_access_token(encrypted) == token


def test_encrypt_empty_token():
    with pytest.raises(ValueError, match="cannot be empty"):
        encrypt_access_token("")


def test_decrypt_empty_token():
    with pytest.raises(ValueError, match="cannot be empty"):
        decrypt_access_token("")


def test_missing_encryption_key(monkeypatch):
    monkeypatch.setattr(settings, "UPSTOX_TOKEN_ENCRYPTION_KEY", "")

    with pytest.raises(RuntimeError, match="not configured"):
        encrypt_access_token("test-token")


def test_invalid_encryption_key(monkeypatch):
    monkeypatch.setattr(settings, "UPSTOX_TOKEN_ENCRYPTION_KEY", "invalid-key")

    with pytest.raises(RuntimeError, match="is invalid"):
        encrypt_access_token("test-token")


def test_decrypt_with_wrong_key(monkeypatch):
    original_key = Fernet.generate_key().decode()
    wrong_key = Fernet.generate_key().decode()

    monkeypatch.setattr(settings, "UPSTOX_TOKEN_ENCRYPTION_KEY", original_key)
    encrypted = encrypt_access_token("test-token")

    monkeypatch.setattr(settings, "UPSTOX_TOKEN_ENCRYPTION_KEY", wrong_key)

    with pytest.raises(ValueError, match="Unable to decrypt"):
        decrypt_access_token(encrypted)
