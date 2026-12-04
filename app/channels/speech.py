"""Urdu voice notes -> text with Whisper hosted on Groq (free tier). Optional: without a key we ask the user to type."""
from openai import AsyncOpenAI

from ..core.config import PROVIDERS, settings


class STTUnavailable(Exception):
    pass


async def transcribe(audio: bytes, filename: str = "voice.ogg") -> str:
    if not settings.GROQ_API_KEY:
        raise STTUnavailable("no GROQ_API_KEY for speech-to-text")
    client = AsyncOpenAI(api_key=settings.GROQ_API_KEY, base_url=PROVIDERS["groq"]["base_url"], timeout=60)
    try:
        r = await client.audio.transcriptions.create(model=settings.STT_MODEL, file=(filename, audio), language="ur")
    except Exception as e:
        raise STTUnavailable(str(e)[:200]) from e
    text = (r.text or "").strip()
    if not text:
        raise STTUnavailable("empty transcript")
    return text
