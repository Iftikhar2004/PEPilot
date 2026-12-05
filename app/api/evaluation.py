"""Agent evaluation endpoints: start a run (background) and read the results."""
from fastapi import APIRouter, Depends

from ..core.config import settings
from ..services import evaluation
from ..services.intake import spawn
from .deps import require_admin, require_staff

router = APIRouter(prefix="/api/eval", dependencies=[Depends(require_staff)])


@router.get("")
def get_eval():
    return {**evaluation.STATE, "scenarios": [{"id": i, "name": n, "expect": e} for i, n, e in evaluation.SCENARIOS],
            "ai_enabled": settings.LLM_ENABLED}


@router.post("/run", dependencies=[Depends(require_admin)])
async def run_eval():
    if evaluation.STATE["status"] != "running":
        spawn(evaluation.run_all())
    return {"ok": True}
