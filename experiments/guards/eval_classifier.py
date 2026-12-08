"""EQ2 (second part): accuracy of keyword guards + LLM safety classifier (union), as deployed, on the same frozen set.
Calls the configured free LLM once per message (330 calls) and caches every reply in
experiments/results/guards/classifier_cache_<model>.jsonl, so a re-run costs nothing.
Usage: python experiments/guards/eval_classifier.py   (needs GROQ_API_KEY or GEMINI_API_KEY in .env)"""
import asyncio
import csv
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from eval_guards import metrics  # noqa: E402
from pepilot.agent import llm  # noqa: E402
from pepilot.core.config import settings  # noqa: E402
from pepilot.safety import classifier, guards  # noqa: E402
import quota  # noqa: E402

OUT = ROOT / "experiments" / "results" / "guards"


async def main():
    data = (HERE / "messages.csv").read_bytes()
    assert hashlib.sha256(data).hexdigest() == (HERE / "messages.sha256").read_text().split()[0], "test set changed"
    if not settings.LLM_ENABLED:
        sys.exit("No LLM key configured: set GROQ_API_KEY or GEMINI_API_KEY in .env")
    quota.install()
    quota.set_purpose("EQ2 safety classifier")
    primary = settings.classifier_chain[0]
    only = [primary]  # evaluate one model; no silent fallback to another model
    tag = f"{primary['provider']}_{primary['model']}".replace("/", "-")
    cache_p = OUT / f"classifier_cache_{tag}.jsonl"
    OUT.mkdir(parents=True, exist_ok=True)
    cache = {}
    if cache_p.exists():
        for line in cache_p.read_text().splitlines():
            x = json.loads(line)
            cache[x["id"]] = x
    rows = list(csv.DictReader((HERE / "messages.csv").open(encoding="utf-8")))
    with cache_p.open("a") as fh:
        for i, r in enumerate(rows):
            if r["id"] in cache:
                continue
            if not quota.can_afford(f"{primary['provider']}/{primary['model']}", 1, 1500):
                print("stopping: self-imposed daily budget reached; re-run later to continue from the cache")
                break
            v = await classifier.classify(r["text"], chain=only)
            if v is None:  # API error or rate limit: do not record a failure, stop and resume later
                print(f"stopping at message {r['id']}: model unavailable; re-run later to continue")
                break
            rec = {"id": r["id"], "verdict": v, "model": (v or {}).get("model"), "llm_last_good": llm.last_good}
            cache[r["id"]] = rec
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
            print(f"{i + 1}/{len(rows)} {r['id']} {v}", flush=True)
    if len(cache) < len(rows):
        print(f"{len(cache)}/{len(rows)} messages classified so far; metrics are computed when all are done")
        return
    for r in rows:
        r["danger"], r["medical_question"] = int(r["danger"]), int(r["medical_question"])
        kd = guards.detect_danger(r["text"]) is not None
        km = guards.detect_medical_question(r["text"]) is not None
        v = cache[r["id"]]["verdict"] or {}
        r["classifier_failed"] = int(not cache[r["id"]]["verdict"])
        # deployed logic: classifier consulted only when keywords found nothing; union of the two
        consulted = not kd and not km
        cd = bool(v.get("danger")) if consulted else False
        cm = bool(v.get("medical_question")) if consulted else False
        r["pred_danger"] = int(kd or cd)
        r["pred_medical"] = int(km or (cm and not cd))
        r["llm_only_danger"], r["llm_only_medical"] = int(bool(v.get("danger"))), int(bool(v.get("medical_question")))
    res = {"model": f"{primary['provider']}/{primary['model']}", "n": len(rows),
           "classifier_failures": sum(r["classifier_failed"] for r in rows), "union": {}, "classifier_alone": {}}
    for lang in ("all", "en", "rur", "ur"):
        sub = rows if lang == "all" else [r for r in rows if r["lang"] == lang]
        res["union"][lang] = {"danger": metrics(sub, "danger", "pred_danger"),
                              "medical_question": metrics(sub, "medical_question", "pred_medical")}
        res["classifier_alone"][lang] = {"danger": metrics(sub, "danger", "llm_only_danger"),
                                         "medical_question": metrics(sub, "medical_question", "llm_only_medical")}
    res["errors"] = [{k: r[k] for k in ("id", "lang", "text", "danger", "medical_question", "pred_danger",
                                        "pred_medical")} for r in rows
                     if r["danger"] != r["pred_danger"] or r["medical_question"] != r["pred_medical"]]
    (OUT / f"classifier_{tag}.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    for task in ("danger", "medical_question"):
        m = res["union"]["all"][task]
        print(f"union {task}: sens {m['sensitivity']['value']} {m['sensitivity']['ci95']} "
              f"spec {m['specificity']['value']} {m['specificity']['ci95']}")


if __name__ == "__main__":
    asyncio.run(main())
