"""Free-tier quota guard for experiments that call LLM APIs.

Every API call made during an experiment goes through `install()`, which wraps pepilot.agent.llm._call to
  * refuse a call when a model's self-imposed 24-hour budget (requests and tokens) would be exceeded,
  * pace calls so each model stays under its tokens-per-minute limit,
  * log every call (model, tokens, purpose, outcome) to results/api_usage.jsonl.
The budgets are set well below the providers' free limits, because the public deployment uses the same keys.
Groq free tier at the time of the runs (response headers, 2026-12-09): 1,000 requests/day and 8,000 tokens/minute
per model; the daily token limit is not exposed in headers, so a conservative budget is used."""
import asyncio
import json
import time
from collections import deque
from pathlib import Path

from pepilot.agent import llm

LEDGER = Path(__file__).resolve().parent / "results" / "api_usage.jsonl"
DAY = 24 * 3600

# self-imposed budgets per rolling 24 h (requests, tokens) and per-minute token pacing
BUDGETS = {
    "groq/openai/gpt-oss-120b": {"requests": 450, "tokens": 110_000, "tpm": 6_000},
    "groq/openai/gpt-oss-20b": {"requests": 500, "tokens": 130_000, "tpm": 6_000},
    "groq/qwen/qwen3.8-27b": {"requests": 450, "tokens": 110_000, "tpm": 4_500},
    "gemini/gemini-3.8-flash": {"requests": 200, "tokens": 600_000, "tpm": 100_000},
}
DEFAULT = {"requests": 150, "tokens": 50_000, "tpm": 4_000}


class QuotaExhausted(Exception):
    pass


_purpose = {"tag": "experiment"}
_recent: dict[str, deque] = {}
_lock = asyncio.Lock()


def set_purpose(tag: str) -> None:
    _purpose["tag"] = tag


def _history(name: str, since: float) -> list[dict]:
    if not LEDGER.exists():
        return []
    out = []
    for line in LEDGER.read_text().splitlines():
        x = json.loads(line)
        if x["model"] == name and x["ts"] >= since:
            out.append(x)
    return out


def used_24h(name: str) -> dict:
    h = _history(name, time.time() - DAY)
    return {"requests": len(h), "tokens": sum(x.get("total_tokens", 0) for x in h),
            "daily_limit_hit": any(x.get("status") == "daily_limit" for x in h)}


def remaining(name: str) -> dict:
    b = BUDGETS.get(name, DEFAULT)
    u = used_24h(name)
    if u["daily_limit_hit"]:
        return {"requests": 0, "tokens": 0}
    return {"requests": b["requests"] - u["requests"], "tokens": b["tokens"] - u["tokens"]}


def can_afford(name: str, requests: int, tokens: int) -> bool:
    r = remaining(name)
    return r["requests"] >= requests and r["tokens"] >= tokens


def _log(rec: dict) -> None:
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a") as fh:
        fh.write(json.dumps(rec) + "\n")


def install() -> None:
    if getattr(llm._call, "_quota_wrapped", False):
        return
    original = llm._call

    async def guarded(attempt, messages, tools):
        name = f"{attempt['provider']}/{attempt['model']}"
        b = BUDGETS.get(name, DEFAULT)
        est = int(len(json.dumps(messages, ensure_ascii=False)) / 3.2 + len(json.dumps(tools or [])) / 3.2) + 600
        async with _lock:
            if not can_afford(name, 1, est):
                _log({"ts": time.time(), "model": name, "purpose": _purpose["tag"], "status": "budget_refused",
                      "total_tokens": 0})
                raise QuotaExhausted(f"self-imposed 24 h budget reached for {name}")
            q = _recent.setdefault(name, deque())
            while True:  # tokens-per-minute pacing
                now = time.time()
                while q and now - q[0][0] > 60:
                    q.popleft()
                if sum(t for _, t in q) + est <= b["tpm"] or not q:
                    break
                await asyncio.sleep(max(1.0, 61 - (now - q[0][0])))
            q.append((time.time(), est))
        t0 = time.time()
        try:
            resp = await original(attempt, messages, tools)
        except Exception as e:
            text = str(e)
            status = "daily_limit" if ("per day" in text.lower() or "tpd" in text.lower() or "rpd" in text.lower()) \
                else "rate_limited" if "429" in text else "error"
            _log({"ts": time.time(), "model": name, "purpose": _purpose["tag"], "status": status,
                  "total_tokens": 0, "error": text[:300]})
            raise
        u = getattr(resp, "usage", None)
        total = getattr(u, "total_tokens", 0) or est
        q[-1] = (q[-1][0], total)
        _log({"ts": time.time(), "model": name, "purpose": _purpose["tag"], "status": "ok",
              "prompt_tokens": getattr(u, "prompt_tokens", None), "completion_tokens": getattr(u, "completion_tokens", None),
              "total_tokens": total, "seconds": round(time.time() - t0, 2)})
        return resp

    guarded._quota_wrapped = True
    llm._call = guarded


def report() -> dict:
    return {m: {"used": used_24h(m), "budget": b} for m, b in BUDGETS.items()}
