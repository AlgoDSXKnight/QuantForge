from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.token_encryption import (
    decrypt_access_token,
    encrypt_access_token,
)
from app.models.oauth_token import OAuthToken


def _normalize_provider(provider: str) -> str:
    normalized = provider.strip().lower()

    if not normalized:
        raise ValueError("Provider cannot be empty.")

    return normalized


def _normalize_expiry(
    expires_at: datetime,
    assume_utc_if_naive: bool = False,
) -> datetime:
    """
    Normalize expiry timestamps to UTC.

    Incoming timestamps must be timezone-aware.
    Naive timestamps retrieved from SQLite are interpreted
    as UTC because SQLite does not preserve timezone metadata.
    """
    if expires_at.tzinfo is None or expires_at.utcoffset() is None:
        if not assume_utc_if_naive:
            raise ValueError(
                "Expiry datetime must be timezone-aware."
            )

        expires_at = expires_at.replace(tzinfo=UTC)

    return expires_at.astimezone(UTC)


def _get_user_token(
    db: Session,
    user_id: int,
    provider: str,
) -> OAuthToken | None:
    return db.scalar(
        select(OAuthToken).where(
            OAuthToken.user_id == user_id,
            OAuthToken.provider == provider,
        )
    )


def save_oauth_token(
    db: Session,
    user_id: int,
    provider: str,
    access_token: str,
    expires_at: datetime,
) -> OAuthToken:
    """
    Encrypt and save a provider token for a specific user.

    Existing credentials for the same user/provider are replaced.
    """
    if user_id <= 0:
        raise ValueError("User ID must be positive.")

    provider = _normalize_provider(provider)
    expires_at = _normalize_expiry(expires_at)
    encrypted_token = encrypt_access_token(access_token)

    try:
        oauth_token = _get_user_token(
            db=db,
            user_id=user_id,
            provider=provider,
        )

        if oauth_token is None:
            oauth_token = OAuthToken(
                user_id=user_id,
                provider=provider,
                encrypted_access_token=encrypted_token,
                expires_at=expires_at,
            )
            db.add(oauth_token)
        else:
            oauth_token.encrypted_access_token = encrypted_token
            oauth_token.expires_at = expires_at

        db.commit()
        db.refresh(oauth_token)

        return oauth_token

    except Exception:
        db.rollback()
        raise


def get_decrypted_access_token(
    db: Session,
    user_id: int,
    provider: str,
) -> str | None:
    """
    Return a decrypted token only if it exists and has not expired.

    Returns None when no token exists or the stored token has expired.
    """
    if user_id <= 0:
        raise ValueError("User ID must be positive.")

    provider = _normalize_provider(provider)

    oauth_token = _get_user_token(
        db=db,
        user_id=user_id,
        provider=provider,
    )

    if oauth_token is None:
        return None

    expiry = _normalize_expiry(
        oauth_token.expires_at,
        assume_utc_if_naive=True,
    )

    if expiry <= datetime.now(UTC):
        return None

    return decrypt_access_token(
        oauth_token.encrypted_access_token
    )


def get_oauth_token_status(
    db: Session,
    user_id: int,
    provider: str,
) -> dict:
    """
    Return safe connection metadata without exposing token material.
    """
    if user_id <= 0:
        raise ValueError("User ID must be positive.")

    provider = _normalize_provider(provider)

    oauth_token = _get_user_token(
        db=db,
        user_id=user_id,
        provider=provider,
    )

    if oauth_token is None:
        return {
            "connected": False,
            "expired": False,
            "expires_at": None,
        }

    expiry = _normalize_expiry(
        oauth_token.expires_at,
        assume_utc_if_naive=True,
    )

    expired = expiry <= datetime.now(UTC)

    return {
        "connected": not expired,
        "expired": expired,
        "expires_at": expiry,
    }


def delete_oauth_token(
    db: Session,
    user_id: int,
    provider: str,
) -> bool:
    """
    Disconnect a provider for the specified user.

    Returns True if a credential was deleted, otherwise False.
    """
    if user_id <= 0:
        raise ValueError("User ID must be positive.")

    provider = _normalize_provider(provider)

    oauth_token = _get_user_token(
        db=db,
        user_id=user_id,
        provider=provider,
    )

    if oauth_token is None:
        return False

    try:
        db.delete(oauth_token)
        db.commit()
        return True

    except Exception:
        db.rollback()
        raise
