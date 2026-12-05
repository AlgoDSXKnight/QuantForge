from datetime import UTC, datetime, timedelta

import pytest
from cryptography.fernet import Fernet
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.models.oauth_token import OAuthToken
from app.models.user import User
from app.database.base import Base
from app.services.oauth_token_service import (
    save_oauth_token,
    get_decrypted_access_token,
    get_oauth_token_status,
    delete_oauth_token,
)


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(
        engine,
        tables=[
            User.__table__,
            OAuthToken.__table__,
        ],
    )

    TestingSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    with TestingSessionLocal() as session:
        yield session

    Base.metadata.drop_all(
        engine,
        tables=[
            OAuthToken.__table__,
            User.__table__,
        ],
    )
    engine.dispose()


@pytest.fixture
def encryption_key(monkeypatch):
    key = Fernet.generate_key().decode()

    monkeypatch.setattr(
        settings,
        "UPSTOX_TOKEN_ENCRYPTION_KEY",
        key,
    )

    return key


@pytest.fixture
def test_users(db_session):
    user1 = User(
        username="user_one",
        email="user1@example.com",
        hashed_password="test_hash_1",
    )

    user2 = User(
        username="user_two",
        email="user2@example.com",
        hashed_password="test_hash_2",
    )

    db_session.add_all([user1, user2])
    db_session.commit()

    db_session.refresh(user1)
    db_session.refresh(user2)

    return user1, user2


def test_save_and_retrieve_oauth_token(
    db_session,
    encryption_key,
    test_users,
):
    user1, _ = test_users

    token = "test-upstox-access-token"

    saved = save_oauth_token(
        db=db_session,
        user_id=user1.id,
        provider="UPSTOX",
        access_token=token,
        expires_at=datetime.now(UTC) + timedelta(hours=5),
    )

    assert saved.user_id == user1.id
    assert saved.provider == "upstox"
    assert saved.encrypted_access_token != token

    retrieved = get_decrypted_access_token(
        db=db_session,
        user_id=user1.id,
        provider="upstox",
    )

    assert retrieved == token


def test_token_is_not_stored_as_plaintext(
    db_session,
    encryption_key,
    test_users,
):
    user1, _ = test_users

    token = "sensitive-access-token"

    save_oauth_token(
        db=db_session,
        user_id=user1.id,
        provider="upstox",
        access_token=token,
        expires_at=datetime.now(UTC) + timedelta(hours=5),
    )

    stored = db_session.scalar(
        select(OAuthToken).where(
            OAuthToken.user_id == user1.id,
            OAuthToken.provider == "upstox",
        )
    )

    assert stored is not None
    assert stored.encrypted_access_token != token
    assert token not in stored.encrypted_access_token


def test_saving_token_replaces_existing_token(
    db_session,
    encryption_key,
    test_users,
):
    user1, _ = test_users

    expiry = datetime.now(UTC) + timedelta(hours=5)

    save_oauth_token(
        db_session,
        user1.id,
        "upstox",
        "old-token",
        expiry,
    )

    save_oauth_token(
        db_session,
        user1.id,
        "upstox",
        "new-token",
        expiry,
    )

    retrieved = get_decrypted_access_token(
        db_session,
        user1.id,
        "upstox",
    )

    assert retrieved == "new-token"

    tokens = db_session.scalars(
        select(OAuthToken).where(
            OAuthToken.user_id == user1.id,
            OAuthToken.provider == "upstox",
        )
    ).all()

    assert len(tokens) == 1


def test_expired_token_is_not_returned(
    db_session,
    encryption_key,
    test_users,
):
    user1, _ = test_users

    save_oauth_token(
        db_session,
        user1.id,
        "upstox",
        "expired-token",
        datetime.now(UTC) - timedelta(hours=1),
    )

    retrieved = get_decrypted_access_token(
        db_session,
        user1.id,
        "upstox",
    )

    assert retrieved is None


def test_token_status(
    db_session,
    encryption_key,
    test_users,
):
    user1, _ = test_users

    save_oauth_token(
        db_session,
        user1.id,
        "upstox",
        "valid-token",
        datetime.now(UTC) + timedelta(hours=5),
    )

    status = get_oauth_token_status(
        db_session,
        user1.id,
        "upstox",
    )

    assert status["connected"] is True
    assert status["expired"] is False
    assert status["expires_at"] is not None


def test_user_token_isolation(
    db_session,
    encryption_key,
    test_users,
):
    user1, user2 = test_users

    save_oauth_token(
        db_session,
        user1.id,
        "upstox",
        "user-one-token",
        datetime.now(UTC) + timedelta(hours=5),
    )

    retrieved = get_decrypted_access_token(
        db_session,
        user2.id,
        "upstox",
    )

    assert retrieved is None


def test_delete_oauth_token(
    db_session,
    encryption_key,
    test_users,
):
    user1, _ = test_users

    save_oauth_token(
        db_session,
        user1.id,
        "upstox",
        "token-to-delete",
        datetime.now(UTC) + timedelta(hours=5),
    )

    deleted = delete_oauth_token(
        db_session,
        user1.id,
        "upstox",
    )

    assert deleted is True

    retrieved = get_decrypted_access_token(
        db_session,
        user1.id,
        "upstox",
    )

    assert retrieved is None


def test_delete_missing_token(
    db_session,
    test_users,
):
    user1, _ = test_users

    deleted = delete_oauth_token(
        db_session,
        user1.id,
        "upstox",
    )

    assert deleted is False


def test_missing_token_status(
    db_session,
    test_users,
):
    user1, _ = test_users

    status = get_oauth_token_status(
        db_session,
        user1.id,
        "upstox",
    )

    assert status == {
        "connected": False,
        "expired": False,
        "expires_at": None,
    }


def test_naive_expiry_is_rejected(
    db_session,
    test_users,
):
    user1, _ = test_users

    with pytest.raises(
        ValueError,
        match="timezone-aware",
    ):
        save_oauth_token(
            db_session,
            user1.id,
            "upstox",
            "test-token",
            datetime.now(),
        )


def test_invalid_user_id_is_rejected(db_session):
    with pytest.raises(
        ValueError,
        match="positive",
    ):
        get_decrypted_access_token(
            db_session,
            0,
            "upstox",
        )