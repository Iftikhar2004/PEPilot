"""PEPilot: agentic AI co-pilot for rabies post-exposure care (PEP). The clinician decides; PEPilot does the rest.
FastAPI app: API + staff dashboard + public web chat + WhatsApp webhook + clock ticker."""
import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .api import approve, cases, chat, evaluation, simulator, surveillance, system, webhooks
from .api.deps import require_staff
from .content.samples import seed_samples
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
    if settings.DEMO_MODE:
        seed_samples()
    tasks = [asyncio.create_task(ticker_forever())]
    chain = " → ".join(f"{a['provider']}/{a['model']}" for a in settings.llm_chain) or "NONE (add GROQ_API_KEY to .env)"
    log.info("PEPilot ready | AI models: %s | WhatsApp: %s | Web chat: /chat", chain,
             "ON (webhook /webhooks/whatsapp)" if settings.whatsapp_enabled else "OFF")
    yield
    for t in tasks:
        t.cancel()


app = FastAPI(title="PEPilot", description="Human-in-the-loop AI co-pilot for rabies post-exposure prophylaxis (PEP)", lifespan=lifespan)
app.include_router(cases.router)
app.include_router(system.router)
app.include_router(simulator.router)
app.include_router(webhooks.router)
app.include_router(chat.router)
app.include_router(approve.router)
app.include_router(evaluation.router)
app.include_router(surveillance.router)
app.mount("/static", StaticFiles(directory=WEB), name="static")


@app.middleware("http")
async def revalidate_pages(request: Request, call_next):
    """Pages and their JS modules must always be revalidated: without this, browsers may reuse a cached old module
    next to a new one after a deploy, and the page silently fails to load. Unchanged files still return 304."""
    response = await call_next(request)
    if request.method == "GET" and not request.url.path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-cache")
    return response


@app.get("/", include_in_schema=False)
def home():
    """Public start page: choose your role (family, hospital, clinician)."""
    return FileResponse(WEB / "home.html")


@app.get("/dashboard", include_in_schema=False, dependencies=[Depends(require_staff)])
def dashboard():
    return FileResponse(WEB / "index.html")


@app.get("/chat", include_in_schema=False)
def web_chat():
    """Public: families and judges open this on any phone (no staff password)."""
    return FileResponse(WEB / "chat.html")


@app.get("/healthz", include_in_schema=False)
def health():
    return {"ok": True}
