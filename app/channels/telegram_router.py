"""Parses raw Telegram updates and hands them to the channel-neutral handlers in inbound.py."""
from . import inbound, telegram

CHANNEL = "telegram"


async def handle_telegram_update(u: dict) -> None:
    if "callback_query" in u:
        cq = u["callback_query"]
        chat_id = str(cq["message"]["chat"]["id"])
        result = await inbound.on_button(CHANNEL, chat_id, cq.get("data", ""))
        await telegram.answer_callback(cq["id"], result)
        if result.startswith("Recorded"):
            await telegram.clear_buttons(chat_id, cq["message"]["message_id"])
        return

    msg = u.get("message")
    if not msg:
        return
    chat_id = str(msg["chat"]["id"])
    if "location" in msg:
        await inbound.on_location(CHANNEL, chat_id, msg["location"]["latitude"], msg["location"]["longitude"])
        return
    voice = msg.get("voice") or msg.get("audio")
    if voice:
        await inbound.on_voice(CHANNEL, chat_id, lambda: telegram.download_file(voice["file_id"]), "voice.ogg")
        return
    if msg.get("text"):
        await inbound.on_text(CHANNEL, chat_id, msg["text"])
