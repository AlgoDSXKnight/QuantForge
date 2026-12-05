from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings


def _get_fernet() -> Fernet:
    key = settings.UPSTOX_TOKEN_ENCRYPTION_KEY.strip()

    if not key:
        raise RuntimeError(
            "UPSTOX_TOKEN_ENCRYPTION_KEY is not configured."
        )

    try:
        return Fernet(key.encode("utf-8"))
    except (ValueError, TypeError) as exc:
        raise RuntimeError(
            "UPSTOX_TOKEN_ENCRYPTION_KEY is invalid."
        ) from exc


def encrypt_access_token(token: str) -> str:
    if not token or not token.strip():
        raise ValueError("Access token cannot be empty.")

    encrypted = _get_fernet().encrypt(token.encode("utf-8"))
    return encrypted.decode("utf-8")


def decrypt_access_token(encrypted_token: str) -> str:
    if not encrypted_token or not encrypted_token.strip():
        raise ValueError("Encrypted access token cannot be empty.")

    try:
        decrypted = _get_fernet().decrypt(
            encrypted_token.encode("utf-8")
        )
        return decrypted.decode("utf-8")
    except InvalidToken as exc:
        raise ValueError(
            "Unable to decrypt access token."
        ) from exc
