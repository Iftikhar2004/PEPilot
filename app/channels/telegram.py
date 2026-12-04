"""Minimal Telegram Bot API client using httpx (no extra library). Free, no limits that matter for a demo."""
import asyncio
import logging
from typing import Optional

import httpx

from ..core.config import settings

log = logging.getLogger("biteback.telegram")
API = "https://api.telegram.org"


def _url(method: str) -> str:
    return f"{API}/bot{settings.TELEGRAM_BOT_TOKEN}/{method}"


async def call(method: str, payload: Optional[dict] = None, timeout: float = 20) -> dict:
    async with httpx.AsyncClient(timeout=timeout) as client:
        r = await client.post(_url(method), json=payload or {})
        data = r.json()
        if not data.get("ok"):
            raise RuntimeError(f"Telegram {method} failed: {data.get('description')}")
        return data["result"]


async def send_message(chat_id: str, text: str, buttons: Optional[list] = None, request_location: bool = False,
                       remove_keyboard: bool = False) -> dict:
    payload: dict = {"chat_id": chat_id, "text": text[:4000], "disable_web_page_preview": True}
    if buttons:
        # buttons: list of rows, each row a list of {"text":..., "data":...}
        payload["reply_markup"] = {
            "inline_keyboard": [[{"text": b["text"], "callback_data": b["data"]} for b in row] for row in buttons]
        }
    elif request_location:
        payload["reply_markup"] = {
            "keyboard": [[{"text": "📍 لوکیشن بھیجیں / Share location", "request_location": True}]],
            "resize_keyboard": True,
            "one_time_keyboard": True,
        }
    elif remove_keyboard:
        payload["reply_markup"] = {"remove_keyboard": True}
    return await call("sendMessage", payload)


async def answer_callback(callback_id: str, text: str = "") -> None:
    try:
        await call("answerCallbackQuery", {"callback_query_id": callback_id, "text": text[:190]})
    except Exception as e:  # not critical
        log.warning("answerCallbackQuery failed: %s", e)


async def clear_buttons(chat_id: str, message_id: int) -> None:
    try:
        await call("editMessageReplyMarkup", {"chat_id": chat_id, "message_id": message_id, "reply_markup": {"inline_keyboard": []}})
    except Exception:
        pass


async def download_file(file_id: str) -> bytes:
    info = await call("getFile", {"file_id": file_id})
    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.get(f"{API}/file/bot{settings.TELEGRAM_BOT_TOKEN}/{info['file_path']}")
        r.raise_for_status()
        return r.content


async def set_webhook() -> None:
    url = f"{settings.PUBLIC_BASE_URL}/webhooks/telegram"
    payload = {"url": url, "allowed_updates": ["message", "callback_query"]}
    if settings.TELEGRAM_WEBHOOK_SECRET:
        payload["secret_token"] = settings.TELEGRAM_WEBHOOK_SECRET
    await call("setWebhook", payload)
    log.info("Telegram webhook set to %s", url)


async def poll_forever(handle_update) -> None:
    """Long polling: works on a laptop with no public URL (no ngrok needed)."""
    try:
        await call("deleteWebhook", {"drop_pending_updates": False})
    except Exception as e:
        log.error("Telegram token problem: %s", e)
        return
    offset = 0
    log.info("Telegram long polling started")
    while True:
        try:
            updates = await call("getUpdates", {"offset": offset, "timeout": 25,
                                                "allowed_updates": ["message", "callback_query"]}, timeout=35)
            for u in updates:
                offset = u["update_id"] + 1
                asyncio.create_task(_safe(handle_update, u))
        except asyncio.CancelledError:
            raise
        except Exception as e:
            log.warning("polling error: %s", e)
            await asyncio.sleep(3)


async def _safe(fn, u):
    try:
        await fn(u)
    except Exception:
        log.exception("update handler crashed")
