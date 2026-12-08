"""Public web chat: a WhatsApp-style page any phone browser can open (no app, no sign-up, no number limit).
Used for testing and as the backup channel. Each browser gets a random, unguessable chat id, and a chat can only
read its own messages."""
import re

from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlmodel import select

from ..channels import inbound
from ..channels.messaging import message_dict
from ..content.templates import render
from ..core.config import settings
from ..core.database import get_session
from ..models import Facility, Message

router = APIRouter(prefix="/api/chat")
CHANNEL = "web"
CHAT_ID = re.compile(r"^web-[0-9a-f]{24,64}$")
MAX_AUDIO = 8 * 1024 * 1024
AUDIO_EXT = {"audio/webm": "webm", "audio/ogg": "ogg", "audio/mp4": "m4a", "audio/mpeg": "mp3", "audio/wav": "wav",
             "audio/x-m4a": "m4a", "audio/aac": "m4a"}


def _check(chat_id: str) -> str:
    if not CHAT_ID.match(chat_id):
        raise HTTPException(400, "invalid chat id")
    return chat_id


@router.get("/meta")
def meta():
    with get_session() as s:
        facs = s.exec(select(Facility).where(Facility.is_referral == False)).all()  # noqa: E712
    return {"welcome": render("welcome"), "demo_mode": settings.DEMO_MODE,
            "facilities": [{"code": f.code, "name": f.name} for f in facs if len(f.code) == 1] if settings.DEMO_MODE else []}


@router.get("/{chat_id}/messages")
def messages(chat_id: str, after: int = 0):
    _check(chat_id)
    with get_session() as s:
        rows = s.exec(select(Message).where(Message.channel == CHANNEL, Message.chat_id == chat_id,
                                            Message.id > after).order_by(Message.id).limit(200)).all()
    return [message_dict(m) for m in rows]


class ChatIn(BaseModel):
    text: str | None = Field(default=None, max_length=1000)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)


@router.post("/{chat_id}/message")
async def send(chat_id: str, body: ChatIn):
    _check(chat_id)
    if body.lat is not None and body.lng is not None:
        await inbound.on_location(CHANNEL, chat_id, body.lat, body.lng)
    elif body.text and body.text.strip():
        await inbound.on_text(CHANNEL, chat_id, body.text)
    else:
        raise HTTPException(400, "send text or a location")
    return {"ok": True}


@router.post("/{chat_id}/voice")
async def voice(chat_id: str, audio: UploadFile = File(...)):
    _check(chat_id)
    data = await audio.read()
    if not data or len(data) > MAX_AUDIO:
        raise HTTPException(400, "voice note missing or too large")
    ext = AUDIO_EXT.get((audio.content_type or "").split(";")[0], "webm")

    async def fetch():
        return data
    await inbound.on_voice(CHANNEL, chat_id, fetch, f"voice.{ext}")
    return {"ok": True}


class ButtonIn(BaseModel):
    data: str = Field(max_length=256)


@router.post("/{chat_id}/button")
async def button(chat_id: str, body: ButtonIn):
    _check(chat_id)
    return {"result": await inbound.on_button(CHANNEL, chat_id, body.data)}
