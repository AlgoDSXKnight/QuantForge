import logging
import secrets
from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

import requests
from fastapi import APIRouter, Depends, HTTPException, Query

logger = logging.getLogger(__name__)
from fastapi.responses import RedirectResponse
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.dependencies import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.services.oauth_token_service import (
    save_oauth_token,
    get_oauth_token_status,
    delete_oauth_token,
)


router = APIRouter(
    prefix="/upstox",
    tags=["Upstox"],
)

UPSTOX_AUTHORIZE_URL = (
    "https://api.upstox.com/v2/login/authorization/dialog"
)

UPSTOX_TOKEN_URL = (
    "https://api.upstox.com/v2/login/authorization/token"
)

INDIA_TZ = ZoneInfo("Asia/Kolkata")


def _validate_configuration():
    required = {
        "UPSTOX_CLIENT_ID": settings.UPSTOX_CLIENT_ID,
        "UPSTOX_CLIENT_SECRET": settings.UPSTOX_CLIENT_SECRET,
        "UPSTOX_REDIRECT_URI": settings.UPSTOX_REDIRECT_URI,
        "UPSTOX_TOKEN_ENCRYPTION_KEY": (
            settings.UPSTOX_TOKEN_ENCRYPTION_KEY
        ),
    }

    missing = [
        name for name, value in required.items()
        if not value.strip()
    ]

    if missing:
        raise HTTPException(
            status_code=500,
            detail=f"Missing configuration: {', '.join(missing)}",
        )


def _create_oauth_state(user_id: int) -> str:
    now = datetime.now(UTC)

    payload = {
        "sub": str(user_id),
        "purpose": "upstox_oauth",
        "nonce": secrets.token_urlsafe(32),
        "iat": now,
        "exp": now + timedelta(minutes=10),
    }

    return jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )


def _validate_oauth_state(state: str) -> int:
    try:
        payload = jwt.decode(
            state,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )

        if payload.get("purpose") != "upstox_oauth":
            raise ValueError("Invalid OAuth state purpose.")

        if not payload.get("nonce"):
            raise ValueError("Invalid OAuth state nonce.")

        user_id = int(payload["sub"])

        if user_id <= 0:
            raise ValueError("Invalid user ID.")

        return user_id

    except (JWTError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired OAuth state.",
        ) from exc


def _get_token_expiry(response_data: dict) -> datetime:
    """
    Prefer the expiry timestamp returned by Upstox.
    Otherwise calculate the next 3:30 AM IST expiry.
    """
    expires_at = response_data.get("expires_at")

    if expires_at is not None:
        try:
            return datetime.fromtimestamp(
                int(expires_at) / 1000,
                tz=UTC,
            )
        except (ValueError, TypeError, OverflowError):
            pass

    now = datetime.now(INDIA_TZ)

    expiry = now.replace(
        hour=3,
        minute=30,
        second=0,
        microsecond=0,
    )

    if now >= expiry:
        expiry += timedelta(days=1)

    return expiry.astimezone(UTC)


@router.get("/connect")
def connect_upstox(
    current_user: User = Depends(get_current_user),
):
    _validate_configuration()

    state = _create_oauth_state(current_user.id)

    params = {
        "client_id": settings.UPSTOX_CLIENT_ID,
        "redirect_uri": settings.UPSTOX_REDIRECT_URI,
        "response_type": "code",
        "state": state,
    }

    authorization_url = (
        f"{UPSTOX_AUTHORIZE_URL}?{urlencode(params)}"
    )

    return RedirectResponse(
        url=authorization_url,
        status_code=302,
    )


@router.get("/callback")
def upstox_callback(
    code: str | None = Query(default=None),
    state: str | None = Query(default=None),
    error: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    if error:
        raise HTTPException(
            status_code=400,
            detail="Upstox authorization was unsuccessful.",
        )

    if not code or not state:
        raise HTTPException(
            status_code=400,
            detail="Authorization code or state is missing.",
        )

    _validate_configuration()

    user_id = _validate_oauth_state(state)

    try:
        response = requests.post(
            UPSTOX_TOKEN_URL,
            headers={
                "accept": "application/json",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            data={
                "code": code,
                "client_id": settings.UPSTOX_CLIENT_ID,
                "client_secret": settings.UPSTOX_CLIENT_SECRET,
                "redirect_uri": settings.UPSTOX_REDIRECT_URI,
                "grant_type": "authorization_code",
            },
            timeout=15,
        )

        response.raise_for_status()

        response_data = response.json()

        access_token = response_data.get("access_token")

        if not access_token:
            raise HTTPException(
                status_code=502,
                detail="Upstox did not return an access token.",
            )

        expires_at = _get_token_expiry(response_data)

        save_oauth_token(
            db=db,
            user_id=user_id,
            provider="upstox",
            access_token=access_token,
            expires_at=expires_at,
        )

        return {
            "message": "Upstox connected successfully.",
            "connected": True,
            "expires_at": expires_at,
        }

    except requests.HTTPError as exc:
        logger.error("Upstox token exchange failed with HTTP %s", exc.response.status_code)

        raise HTTPException(
            status_code=502,
            detail="Upstox rejected the token exchange. Check backend logs.",
        ) from exc

    except requests.RequestException as exc:
        logger.error("Upstox connection error: %s", type(exc).__name__)

        raise HTTPException(
            status_code=502,
            detail="Unable to communicate with Upstox.",
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=502,
            detail="Invalid response received from Upstox.",
        ) from exc


@router.get("/status")
def upstox_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    status_data = get_oauth_token_status(
        db=db,
        user_id=current_user.id,
        provider="upstox",
    )

    return status_data


@router.delete("/disconnect")
def disconnect_upstox(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    deleted = delete_oauth_token(
        db=db,
        user_id=current_user.id,
        provider="upstox",
    )

    return {
        "message": (
            "Upstox disconnected successfully."
            if deleted
            else "No Upstox connection found."
        ),
        "disconnected": deleted,
    }