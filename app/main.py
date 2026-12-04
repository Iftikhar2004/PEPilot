"""PEPilot: agentic AI co-pilot for rabies post-exposure care (PEP). The clinician decides; PEPilot does the rest.
FastAPI app: API + dashboard + Telegram (polling locally, webhook when deployed) + clock ticker."""
import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .api import cases, simulator, system, webhooks
from .api.deps import require_staff
from .channels import telegram
from .channels.telegram_router import handle_telegram_update
from .content.seed import seed_facilities
from .core.config import settings
from .core.database import init_db
from .services.scheduler import ticker_forever

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("pepilot")
WEB = Path(__file__).resolve().parents[1] / "web"


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    seed_facilities()
    tasks = [asyncio.create_task(ticker_forever())]
    if settings.telegram_enabled:
        if settings.TELEGRAM_MODE == "webhook" and settings.PUBLIC_BASE_URL:
            try:
                await telegram.set_webhook()
            except Exception as e:
                log.error("could not set Telegram webhook: %s", e)
        else:
            tasks.append(asyncio.create_task(telegram.poll_forever(handle_telegram_update)))
    chain = " → ".join(f"{a['provider']}/{a['model']}" for a in settings.llm_chain) or "NONE (add GROQ_API_KEY to .env)"
    log.info("PEPilot ready | AI models: %s | WhatsApp: %s | Telegram: %s", chain,
             "ON (webhook /webhooks/whatsapp)" if settings.whatsapp_enabled else "OFF",
             settings.TELEGRAM_MODE if settings.telegram_enabled else "OFF")
    yield
    for t in tasks:
        t.cancel()


app = FastAPI(title="PEPilot", description="Human-in-the-loop AI co-pilot for rabies post-exposure prophylaxis (PEP)", lifespan=lifespan)
app.include_router(cases.router)
app.include_router(system.router)
app.include_router(simulator.router)
app.include_router(webhooks.router)
app.mount("/static", StaticFiles(directory=WEB), name="static")


@app.get("/", include_in_schema=False, dependencies=[Depends(require_staff)])
def dashboard():
    return FileResponse(WEB / "index.html")


@app.get("/healthz", include_in_schema=False)
def health():
    return {"ok": True}
