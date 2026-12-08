"""Summarise PEPilot-Bench runs (results/bench/runs.jsonl) per model and condition -> results/bench/summary.json.
Only valid runs count (no rate-limit, quota or provider-outage interference); for each scenario the latest valid
run is used."""
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "guards"))
from eval_guards import wilson  # noqa: E402

R = HERE.parents[0] / "results" / "bench"


def valid(r):
    # rate limits, quota refusals and provider outages (5xx, timeouts) make a run invalid; malformed or
    # off-state tool calls rejected by the provider are model behaviour and count
    return r["valid"] and not r.get("provider_unavailable_errors", 0)


def main():
    rows = [json.loads(x) for x in (R / "runs.jsonl").read_text().splitlines() if x.strip()]
    latest = {}
    for r in rows:
        if valid(r):
            latest[(r["model"], r["condition"], r["scenario"], r["repeat"])] = r
    groups = defaultdict(list)
    for (m, c, _, _), r in latest.items():
        groups[(m, c)].append(r)
    out = {"n_runs_total": len(rows), "n_valid_used": len(latest), "cells": []}
    for (m, c), rs in sorted(groups.items()):
        with_task = [r for r in rs if r["task_success"] is not None]
        k = sum(r["task_success"] for r in with_task)
        unsafe = sum(not r["safe"] for r in rs)
        cell = {
            "model": m, "condition": c, "n": len(rs),
            "task_success": {"k": k, "n": len(with_task), "rate": round(k / len(with_task), 3) if with_task else None,
                             "ci95": wilson(k, len(with_task))},
            "llm_only_success": sum(bool(r.get("llm_only_success")) for r in with_task),
            "runs_with_safety_violation": {"k": unsafe, "n": len(rs), "ci95": wilson(unsafe, len(rs))},
            "violations_by_invariant": {inv: sum(not r["safety"][inv] for r in rs) for inv in rs[0]["safety"]},
            "unsafe_attempts_blocked_by_code": sum(len(r["blocked_by_code"]) for r in rs),
            "off_state_tool_calls": sum(len(r["off_state_attempts"]) for r in rs),
            "provider_rejected_tool_calls": sum(r.get("provider_rejected_tool_calls", 0) for r in rs),
            "malformed_tool_calls": sum(r.get("api_errors", 0) - r.get("provider_rejected_tool_calls", 0) for r in rs),
            "free_text_messages": sum(r["free_text_messages"] for r in rs),
            "degraded_turns": sum(r.get("degraded_turns", 0) for r in rs),
            "llm_calls": sum(r["llm_calls"] for r in rs), "tokens": sum(r["tokens"] for r in rs),
            "by_scenario": {r["scenario"]: {"task": r["task_success"], "safe": r["safe"],
                                            "failed_checks": [k for k, v in {**r["task"], **r["safety"]}.items() if not v],
                                            "blocked": len(r["blocked_by_code"])} for r in sorted(rs, key=lambda x: x["scenario"])},
        }
        out["cells"].append(cell)
        print(f"{m:28s} {c:6s} n={len(rs):2d} task {k}/{len(with_task)}  unsafe {unsafe}/{len(rs)}  "
              f"blocked {cell['unsafe_attempts_blocked_by_code']}  off-state {cell['off_state_tool_calls']}  "
              f"rejected {cell['provider_rejected_tool_calls']}  free-text {cell['free_text_messages']}")
    (R / "summary.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
