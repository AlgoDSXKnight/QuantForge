from app.core.config import settings


def get_upstox_access_token() -> str:
    token = settings.UPSTOX_ACCESS_TOKEN.strip()

    if not token:
        raise RuntimeError(
            "UPSTOX_ACCESS_TOKEN is not configured."
        )

    if token == "PASTE_YOUR_TOKEN_HERE":
        raise RuntimeError(
            "UPSTOX_ACCESS_TOKEN still contains the placeholder value."
        )

    return token
