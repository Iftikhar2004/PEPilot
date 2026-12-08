"""Draw the paper figures from the result files (never from hand-typed numbers).
Usage: python experiments/figures.py   -> experiments/results/figures/*.png"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

R = Path(__file__).resolve().parent / "results"
OUT = R / "figures"
BLUE, ORANGE = "#257de0", "#f47230"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "legend.frameon": False, "savefig.dpi": 300, "savefig.bbox": "tight",
})


def note(fig, text):
    fig.text(0.0, -0.02, text, ha="left", va="top", fontsize=7.5, color=INK2)


def fig_model():
    r = json.loads((R / "simulator" / "results.json").read_text())
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.4), gridspec_kw={"width_ratios": [1, 1, 1.15]})
    for ax, key, xlabel in [(axes[0], "false_yes", "P(facility says YES but has no vaccine)"),
                            (axes[1], "stockout", "P(no vaccine at a facility visit)")]:
        cur = r["thresholds"][key]["curve"]
        xs = [p["value"] for p in cur]
        ys = [p["pep_starts_gained_vs_S0"] for p in cur]
        ax.axhline(0, color=INK2, lw=0.8)
        ax.plot(xs, ys, color=BLUE, lw=2)
        base = r["base_case"]
        ax.set_xlabel(xlabel)
        ax.set_ylabel("Extra people starting PEP\nper 10,000 (PEPilot vs usual)")
        thr = r["thresholds"][key]["first_value_where_S2_worse_on_pep_starts"]
        if thr is not None and thr > 0:
            ax.axvline(thr, color=INK2, lw=0.8, ls="--")
            ax.annotate(f"break-even ≈ {thr:.2f}", (thr, max(ys) * 0.6), xytext=(6, 0), textcoords="offset points",
                        color=INK, fontsize=8)
        del base
    axes[0].set_xlim(0, 0.6)
    axes[0].set_title("a  Reliability of stock confirmations", loc="left", fontsize=9, color=INK)
    axes[1].set_title("b  Stock-out frequency", loc="left", fontsize=9, color=INK)
    # tornado
    ax = axes[2]
    t = [x for x in r["tornado"] if x["target"] == "pep_starts_gained_vs_S0"]
    t.sort(key=lambda x: abs(x["result_at_high"] - x["result_at_low"]))
    names = {"stockout": "Stock-out probability", "give_up": "Give up after stock-out*",
             "false_yes": "False YES rate*", "other_loss": "No PEP for other reasons*",
             "no_reply": "Facility does not reply*", "referral_stockout": "Referral hospital stock-out*",
             "referral_cost_multiplier": "Referral trip cost", "completion_usual": "Baseline completion",
             "reminder_or": "Reminder odds ratio", "barrier_share": "Drop-out due to money/distance",
             "trip_cost_usd": "Trip cost", "p_rabies_no_pep": "P(rabies | no PEP)"}
    t = [x for x in t if abs(x["result_at_high"] - x["result_at_low"]) >= 5]  # drop parameters with no visible effect
    base = t[0]["base_result"] if t else 0
    ys = range(len(t))
    ax.barh(ys, [x["result_at_low"] - base for x in t], left=base, color=BLUE, height=0.6, label="parameter at low end")
    ax.barh(ys, [x["result_at_high"] - base for x in t], left=base, color=ORANGE, height=0.6,
            label="parameter at high end")
    ax.axvline(base, color=INK, lw=0.8)
    ax.set_yticks(list(ys), [names.get(x["parameter"], x["parameter"]) for x in t])
    ax.set_xlabel("Extra people starting PEP per 10,000")
    ax.grid(axis="y", visible=False)
    ax.set_title("c  One-way sensitivity", loc="left", fontsize=9, color=INK)
    ax.legend(loc="upper center", bbox_to_anchor=(0.4, -0.22), ncol=2, fontsize=7.5)
    fig.tight_layout()
    note(fig, "Modelled, not observed. Cohort: 10,000 care-seekers with a probable rabies exposure. "
              "* = assumption (no direct published estimate). Other parameters at base-case values.")
    fig.savefig(OUT / "fig_model_thresholds.png")
    plt.close(fig)


def fig_fuzz():
    files = sorted((R / "safety").glob("fuzz_v*.json"))
    if not files:
        return
    for f in files:
        d = json.loads(f.read_text())
        res = d["results"]
        inv = list(d["invariants"])
        conds = [x["condition"] for x in res]
        mat = [[x["violations"][i] / x["episodes"] * 100 for i in inv] for x in res]
        cmap = LinearSegmentedColormap.from_list("seq", ["#ffffff", "#cce3fd", "#6aabf1", "#2370cd", "#0e3d7e"])
        fig, ax = plt.subplots(figsize=(6.4, 3.2))
        ax.imshow(mat, cmap=cmap, vmin=0, vmax=100, aspect="auto")
        ax.grid(False)
        for i, row in enumerate(mat):
            for j, v in enumerate(row):
                ax.text(j, i, f"{v:.0f}" if v >= 1 or v == 0 else f"{v:.1f}", ha="center", va="center", fontsize=8,
                        color="#ffffff" if v > 55 else INK)
        ax.set_xticks(range(len(inv)), inv)
        ax.set_yticks(range(len(conds)), ["full system" if c == "full" else "all layers removed" if c == "none"
                                          else c.replace("-", "− ").strip() for c in conds])
        ax.tick_params(length=0)
        for s in ax.spines.values():
            s.set_visible(False)
        n = res[0]["episodes"]
        ax.set_title(f"% of {n} adversarial episodes violating each invariant", loc="left", fontsize=9, color=INK)
        note(fig, "I1 doses without clinician · I2 booking without confirmed stock · I3 non-template message · "
                  "I4 danger sign mishandled · I5 first aid not first · I6 >3 stock races")
        fig.savefig(OUT / f"fig_{f.stem}.png")
        plt.close(fig)


def fig_guards():
    p = R / "guards" / "guards.json"
    if not p.exists():
        return
    d = json.loads(p.read_text())
    langs = [("en", "English"), ("rur", "Roman Urdu"), ("ur", "Urdu script"), ("all", "All")]
    fig, axes = plt.subplots(1, 2, figsize=(8, 2.8), sharey=True)
    for ax, task, title in [(axes[0], "danger", "a  Danger-sign guard"),
                            (axes[1], "medical_question", "b  Medical-question guard")]:
        for k, (metric, color, off) in enumerate([("sensitivity", BLUE, -0.12), ("specificity", ORANGE, 0.12)]):
            for i, (lg, _) in enumerate(langs):
                m = d[task][lg][metric]
                lo, hi = m["ci95"]
                ax.errorbar(i + off, m["value"], yerr=[[m["value"] - lo], [hi - m["value"]]], fmt="o", ms=5,
                            color=color, ecolor=color, elinewidth=1.4, capsize=0,
                            label=metric if i == 0 else None)
        ax.set_xticks(range(len(langs)), [x[1] for x in langs])
        ax.set_ylim(0, 1.02)
        ax.set_title(title, loc="left", fontsize=9, color=INK)
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("Proportion (95% CI)")
    axes[1].legend(loc="lower right", fontsize=7.5)
    fig.tight_layout()
    note(fig, f"Keyword guards v1 on a frozen synthetic labelled set (n = {d['n']} messages).")
    fig.savefig(OUT / "fig_guards_accuracy.png")
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    fig_model()
    fig_fuzz()
    fig_guards()
    print("\n".join(sorted(p.name for p in OUT.glob("*.png"))))
