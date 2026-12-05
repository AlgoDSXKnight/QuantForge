import asyncio
import json
import logging

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect, status
from jose import JWTError, jwt

from app.core.config import settings
from app.market_data.providers.openalgo.client import OpenAlgoProvider

logger = logging.getLogger(__name__)
ws_router = APIRouter(tags=["WebSocket Market Data"])


def _verify_ws_token(token: str | None) -> str | None:
    if not token:
        return None
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload.get("sub")
    except JWTError:
        return None


@ws_router.websocket("/ws/market-data")
async def market_data_stream(
    websocket: WebSocket,
    token: str | None = Query(default=None),
):
    username = _verify_ws_token(token)
    if not username:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await websocket.accept()
    provider = OpenAlgoProvider()
    subscribed: list[dict[str, str]] = []
    loop = asyncio.get_running_loop()

    def on_quote(data: dict):
        asyncio.run_coroutine_threadsafe(
            websocket.send_text(json.dumps({"type": "quote", "data": data}, default=str)),
            loop,
        )

    await websocket.send_json(
        {
            "type": "status",
            "user": username,
            "openalgo_configured": provider.is_configured,
            "message": (
                "Connected to QuantForge market stream."
                if provider.is_configured
                else "Connected in standby mode: OPENALGO_API_KEY is not configured."
            ),
        }
    )

    try:
        while True:
            raw_msg = await websocket.receive_text()
            try:
                msg = json.loads(raw_msg)
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "message": "Invalid JSON payload."})
                continue

            action = msg.get("action")
            instruments = msg.get("instruments", [])
            if action == "subscribe" and isinstance(instruments, list):
                if not provider.is_configured:
                    await websocket.send_json(
                        {
                            "type": "error",
                            "message": "Cannot subscribe: OPENALGO_API_KEY is not configured.",
                        }
                    )
                    continue
                subscribed = instruments
                provider.subscribe_quotes(instruments, on_data_received=on_quote)
                await websocket.send_json({"type": "subscribed", "instruments": instruments})
            elif action == "unsubscribe":
                if subscribed:
                    provider.unsubscribe_quotes(subscribed)
                    subscribed = []
                await websocket.send_json({"type": "unsubscribed"})
            elif action == "ping":
                await websocket.send_json({"type": "pong"})
            else:
                await websocket.send_json({"type": "error", "message": "Unsupported action."})
    except WebSocketDisconnect:
        if subscribed:
            try:
                provider.unsubscribe_quotes(subscribed)
            except Exception as exc:
                logger.debug("Cleanup unsubscribe skipped: %s", exc)
