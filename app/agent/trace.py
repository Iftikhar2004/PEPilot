"""Agent Brain trace: every trigger, plan, tool call and guard decision is stored and streamed live."""
import json
from typing import Any, Optional

from ..core import events as bus
from ..core.database import get_session
from ..models import AgentEvent


def _dump(v: Any) -> Optional[str]:
    if v is None:
        return None
    return json.dumps(v, ensure_ascii=False, default=str)


def log_event(case_id: Optional[int], kind: str, *, actor: str = "system", tool: Optional[str] = None,
              input: Any = None, output: Any = None, reason: Optional[str] = None,
              duration_ms: Optional[int] = None) -> AgentEvent:
    ev = AgentEvent(case_id=case_id, kind=kind, actor=actor, tool=tool, input_json=_dump(input),
                    output_json=_dump(output), reason=reason, duration_ms=duration_ms)
    with get_session() as s:
        s.add(ev)
        s.commit()
        s.refresh(ev)
    bus.publish({"type": "agent_event", "event": event_dict(ev)})
    return ev


def event_dict(ev: AgentEvent) -> dict:
    return {
        "id": ev.id, "case_id": ev.case_id, "ts": ev.ts, "kind": ev.kind, "actor": ev.actor, "tool": ev.tool,
        "input": json.loads(ev.input_json) if ev.input_json else None,
        "output": json.loads(ev.output_json) if ev.output_json else None,
        "reason": ev.reason, "duration_ms": ev.duration_ms,
    }
