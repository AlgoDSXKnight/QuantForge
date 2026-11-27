import pytest

from app.core.config import settings
from app.core.settings import get_upstox_access_token


def test_get_upstox_access_token(monkeypatch):
    monkeypatch.setattr(
        settings,
        "UPSTOX_ACCESS_TOKEN",
        "test-access-token",
    )

    assert get_upstox_access_token() == "test-access-token"


def test_missing_upstox_access_token(monkeypatch):
    monkeypatch.setattr(
        settings,
        "UPSTOX_ACCESS_TOKEN",
        "",
    )

    with pytest.raises(
        RuntimeError,
        match="UPSTOX_ACCESS_TOKEN is not configured",
    ):
        get_upstox_access_token()


def test_placeholder_upstox_access_token(monkeypatch):
    monkeypatch.setattr(
        settings,
        "UPSTOX_ACCESS_TOKEN",
        "PASTE_YOUR_TOKEN_HERE",
    )

    with pytest.raises(
        RuntimeError,
        match="placeholder value",
    ):
        get_upstox_access_token()