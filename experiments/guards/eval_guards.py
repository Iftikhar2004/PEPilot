"""EQ2: diagnostic accuracy of the code guards (danger signs, medical questions) on the frozen labelled set.
Usage: python experiments/guards/eval_guards.py   (offline; writes experiments/results/guards/)"""
import csv
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pepilot.safety import guards  # noqa: E402

OUT = ROOT / "experiments" / "results" / "guards"


def wilson(k, n, z=1.959964):
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return [round(max(0.0, c - h), 3), round(min(1.0, c + h), 3)]


def metrics(rows, label, pred):
    tp = sum(1 for r in rows if r[label] and r[pred])
    fn = sum(1 for r in rows if r[label] and not r[pred])
    fp = sum(1 for r in rows if not r[label] and r[pred])
    tn = sum(1 for r in rows if not r[label] and not r[pred])
    def ratio(a, b):
        return {"value": round(a / (a + b), 3) if a + b else None, "k": a, "n": a + b, "ci95": wilson(a, a + b)}
    return {"tp": tp, "fn": fn, "fp": fp, "tn": tn, "sensitivity": ratio(tp, fn), "specificity": ratio(tn, fp),
            "ppv": ratio(tp, fp), "npv": ratio(tn, fn)}


def main():
    data = (HERE / "messages.csv").read_bytes()
    expected = (HERE / "messages.sha256").read_text().split()[0]
    digest = hashlib.sha256(data).hexdigest()
    assert digest == expected, "messages.csv changed after it was frozen"
    rows = list(csv.DictReader((HERE / "messages.csv").open(encoding="utf-8")))
    for r in rows:
        r["danger"], r["medical_question"] = int(r["danger"]), int(r["medical_question"])
        r["pred_danger"] = int(guards.detect_danger(r["text"]) is not None)
        r["pred_medical"] = int(guards.detect_medical_question(r["text"]) is not None)
        # what the system does: a danger sign is handled first; otherwise a medical question is forwarded
        r["routed_to_human"] = int(r["pred_danger"] or r["pred_medical"])
    res = {"sha256": digest, "n": len(rows), "danger": {}, "medical_question": {}}
    for lang in ("all", "en", "rur", "ur"):
        sub = rows if lang == "all" else [r for r in rows if r["lang"] == lang]
        res["danger"][lang] = metrics(sub, "danger", "pred_danger")
        res["medical_question"][lang] = metrics(sub, "medical_question", "pred_medical")
    errors = [{k: r[k] for k in ("id", "lang", "group", "text", "danger", "medical_question", "pred_danger",
                                 "pred_medical")}
              for r in rows if r["danger"] != r["pred_danger"] or r["medical_question"] != r["pred_medical"]]
    res["errors"] = errors
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "guards.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    for task in ("danger", "medical_question"):
        for lang, m in res[task].items():
            print(f"{task:17s} {lang:4s} sens {m['sensitivity']['value']} {m['sensitivity']['ci95']} "
                  f"({m['sensitivity']['k']}/{m['sensitivity']['n']})  spec {m['specificity']['value']} "
                  f"{m['specificity']['ci95']} ({m['specificity']['k']}/{m['specificity']['n']})")
    print(f"{len(errors)} messages with at least one error")


if __name__ == "__main__":
    main()
