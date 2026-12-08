"""Run the decision model: base case, calibration check, probabilistic sensitivity analysis (PSA), scenario,
one-way (tornado) and threshold analyses. Writes CSV/JSON to experiments/results/simulator/.
Usage: python experiments/simulator/run.py [--draws 10000] [--seed 20261209]"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from model import COHORT, base_values, evaluate, load_params, sample

OUT = Path(__file__).resolve().parents[1] / "results" / "simulator"
OUTCOMES = ["no_pep", "started", "wasted_trips", "travel_cost_usd", "completed", "deaths"]
# decision quantities (positive = S2 better)
DIFFS = {
    "pep_starts_gained_vs_S0": lambda r: r["S2"]["started"] - r["S0"]["started"],
    "wasted_trips_avoided_vs_S0": lambda r: r["S0"]["wasted_trips"] - r["S2"]["wasted_trips"],
    "travel_cost_saved_vs_S0": lambda r: r["S0"]["travel_cost_usd"] - r["S2"]["travel_cost_usd"],
    "courses_completed_gained_vs_S0": lambda r: r["S2"]["completed"] - r["S0"]["completed"],
    "courses_completed_gained_vs_S1": lambda r: r["S2"]["completed"] - r["S1"]["completed"],
    "deaths_averted_vs_S0": lambda r: r["S0"]["deaths"] - r["S2"]["deaths"],
}


def summary(a):
    a = np.asarray(a, dtype=float)
    return {"mean": float(a.mean()), "p2_5": float(np.percentile(a, 2.5)), "p97_5": float(np.percentile(a, 97.5))}


def bounds(v, rng):
    """Low/high values for one-way analysis: uniform bounds or 2.5/97.5 percentiles of the distribution."""
    if v["dist"] == "uniform":
        return v["low"], v["high"]
    from model import sample as smp
    d = smp({"p": v}, 200_000, rng)["p"]
    return float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def main(draws, seed):
    OUT.mkdir(parents=True, exist_ok=True)
    spec = load_params()
    base = base_values(spec)
    rng = np.random.default_rng(seed)
    report = {"cohort": COHORT, "draws": draws, "seed": seed, "label": "MODELLED, NOT OBSERVED"}

    # 1. base case
    b = evaluate(base)
    report["base_case"] = {st: {k: float(v) for k, v in o.items()} for st, o in b.items()}
    report["base_case_diffs"] = {k: float(f(b)) for k, f in DIFFS.items()}

    # 2. calibration check against published usual-care values
    report["calibration"] = {
        "no_pep_after_seeking_care_S0": {"model": float(b["S0"]["no_pep"] / COHORT), "target": 0.15,
                                         "source": "R1204 (Tanzania)"},
        "completion_given_start_S0": {"model": float(b["S0"]["completion_given_start"]), "target": 0.57,
                                      "source": "R0131 (pooled, India)"},
    }

    # 3. PSA
    x = sample(spec, draws, rng)
    r = evaluate(x)
    report["psa"] = {st: {k: summary(r[st][k]) for k in OUTCOMES} for st in r}
    report["psa_diffs"] = {}
    for k, f in DIFFS.items():
        d = f(r)
        report["psa_diffs"][k] = {**summary(d), "p_S2_better": float((d > 0).mean())}
    with (OUT / "psa_draws.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        keys = list(x)
        w.writerow(keys + [f"{st}_{o}" for st in r for o in OUTCOMES])
        for i in range(draws):
            w.writerow([f"{x[k][i]:.6g}" for k in keys] + [f"{r[st][o][i]:.6g}" for st in r for o in OUTCOMES])

    # 4. scenarios (pre-specified)
    scen = {
        "base": {},
        "low completion setting (26.5%, Rwanda R0187)": {"completion_usual": 0.265},
        "high completion setting (80.4%, Bengaluru R0109)": {"completion_usual": 0.804},
        "national stock-out crisis (stock-out 0.5, cf. R0098)": {"stockout": 0.5},
        "well-stocked system (stock-out 0.05)": {"stockout": 0.05},
        "escalation prevents 25% of barrier drop-outs": {"escalation_effect": 0.25},
        "escalation prevents 50% of barrier drop-outs": {"escalation_effect": 0.5},
        "weak reminder effect (OR 1.2)": {"reminder_or": 1.2},
        "facilities rarely answer (no-reply 0.7)": {"no_reply": 0.7},
    }
    rows = []
    for name, over in scen.items():
        rr = evaluate({**base, **over})
        rows.append({"scenario": name, **{k: round(float(f(rr)), 2) for k, f in DIFFS.items()},
                     **{f"{st}_completed": round(float(rr[st]["completed"]), 1) for st in rr}})
    report["scenarios"] = rows

    # 5. one-way sensitivity (tornado) on two decision quantities
    torn = []
    for k, v in spec.items():
        if v["dist"] == "fixed":
            continue
        lo, hi = bounds(v, np.random.default_rng(seed))
        for target in ("pep_starts_gained_vs_S0", "courses_completed_gained_vs_S0", "wasted_trips_avoided_vs_S0"):
            f = DIFFS[target]
            torn.append({"parameter": k, "label": v.get("label", k), "type": v.get("type"), "target": target,
                         "low_value": lo, "high_value": hi,
                         "result_at_low": float(f(evaluate({**base, k: lo}))),
                         "result_at_high": float(f(evaluate({**base, k: hi}))),
                         "base_result": float(f(b))})
    report["tornado"] = torn

    # 6. threshold analyses: where does S2 stop beating S0?
    thr = {}
    for k, grid in {"stockout": np.linspace(0, 0.9, 91), "no_reply": np.linspace(0, 0.99, 100),
                    "false_yes": np.linspace(0, 1.0, 101)}.items():
        pts = []
        for val in grid:
            rr = evaluate({**base, k: float(val)})
            pts.append({"value": float(val), "pep_starts_gained_vs_S0": float(DIFFS["pep_starts_gained_vs_S0"](rr)),
                        "wasted_trips_avoided_vs_S0": float(DIFFS["wasted_trips_avoided_vs_S0"](rr)),
                        "travel_cost_saved_vs_S0": float(DIFFS["travel_cost_saved_vs_S0"](rr))})
        neg = [p["value"] for p in pts if p["pep_starts_gained_vs_S0"] < 0]
        thr[k] = {"curve": pts, "first_value_where_S2_worse_on_pep_starts": neg[0] if neg else None,
                  "first_value_where_travel_cost_higher":
                      next((p["value"] for p in pts if p["travel_cost_saved_vs_S0"] < 0), None)}
    report["thresholds"] = thr

    (OUT / "results.json").write_text(json.dumps(report, indent=1))
    with (OUT / "scenarios.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with (OUT / "tornado.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(torn[0]))
        w.writeheader()
        w.writerows(torn)
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--draws", type=int, default=10_000)
    ap.add_argument("--seed", type=int, default=20261209)
    a = ap.parse_args()
    rep = main(a.draws, a.seed)
    print(json.dumps({"calibration": rep["calibration"], "base_case_diffs": rep["base_case_diffs"],
                      "psa_diffs": rep["psa_diffs"]}, indent=1))
