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
                                          else "without " + " and ".join(c.strip("-").replace("_", " ").split("-")) for c in conds])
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
    kw = json.loads(p.read_text())
    cl_files = sorted((R / "guards").glob("classifier_*.json"))
    un = json.loads(cl_files[0].read_text())["union"] if cl_files else None
    langs = [("en", "English"), ("rur", "Roman\nUrdu"), ("ur", "Urdu\nscript"), ("all", "All")]
    fig, axes = plt.subplots(2, 2, figsize=(8, 4.2), sharex=True, sharey="row", gridspec_kw={"height_ratios": [1.6, 1]})
    for col, task, title in [(0, "danger", "Danger signs"), (1, "medical_question", "Medical questions")]:
        for row, metric in [(0, "sensitivity"), (1, "specificity")]:
            ax = axes[row][col]
            series = [("keywords only", BLUE, -0.12, lambda lg: kw[task][lg])]
            if un:
                series.append(("keywords + LLM classifier", ORANGE, 0.12, lambda lg: un[lg][task]))
            for name, color, off, get in series:
                for i, (lg, _) in enumerate(langs):
                    m = get(lg)[metric]
                    lo, hi = m["ci95"]
                    ax.errorbar(i + off, m["value"], yerr=[[m["value"] - lo], [hi - m["value"]]], fmt="o", ms=5,
                                color=color, elinewidth=1.4, capsize=0, label=name if i == 0 else None)
            ax.set_ylim((0, 1.03) if row == 0 else (0.7, 1.01))
            ax.grid(axis="x", visible=False)
            if row == 0:
                ax.set_title(f"{'ab'[col]}  {title}", loc="left", fontsize=9, color=INK)
            if col == 0:
                ax.set_ylabel(metric.capitalize() + " (95% CI)")
    axes[1][0].set_xticks(range(len(langs)), [x[1] for x in langs])
    axes[1][1].set_xticks(range(len(langs)), [x[1] for x in langs])
    axes[0][1].legend(loc="lower right", fontsize=7.5)
    fig.tight_layout()
    note(fig, f"Frozen synthetic labelled set, n = {kw['n']} messages. LLM classifier: gpt-oss-20b (free tier), "
              "consulted only when the keywords find nothing.")
    fig.savefig(OUT / "fig_guards_accuracy.png")
    plt.close(fig)

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    fig_model()
    fig_fuzz()
    fig_guards()
    print("\n".join(sorted(p.name for p in OUT.glob("*.png"))))


def fig_architecture():
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
    fig, ax = plt.subplots(figsize=(10, 4.6))
    ax.set_xlim(0, 100)
    ax.set_ylim(-2, 48)
    ax.axis("off")
    LIGHT, MID = "#eef5fd", "#cce3fd"

    def box(x, y, w, h, title, lines, fill=LIGHT, edge=BLUE):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.2", fc=fill, ec=edge, lw=1.2))
        ax.text(x + w / 2, y + h - 2.2, title, ha="center", va="top", fontsize=8.6, weight="bold", color=INK)
        for i, ln in enumerate(lines):
            ax.text(x + w / 2, y + h - 5.6 - i * 2.9, ln, ha="center", va="top", fontsize=7.2, color=INK)

    def arrow(x1, y1, x2, y2, label=None, both=False):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="<|-|>" if both else "-|>", mutation_scale=9,
                                     color=INK2, lw=1))
        if label:  # vertical arrows: label to the right of the arrow
            ax.text(x1 + 1.0, (y1 + y2) / 2, label, ha="left", va="center", fontsize=6.8, color=INK2)

    box(0.5, 27, 15, 19, "Family", ["WhatsApp Cloud API", "web chat", "Urdu voice notes", "(speech-to-text)"])
    box(21, 27, 17, 19, "Code safety guards", ["first aid at once", "danger signs → human", "medical questions",
                                              "→ clinician", "LLM safety classifier"], fill=MID)
    box(43.5, 27, 15.5, 19, "LLM agent", ["one agent, tool calls", "model fallback chain", "free tiers",
                                         "≤ 12 calls / turn"])
    box(64.5, 27, 17, 19, "Tool layer", ["state machine gate", "safety preconditions", "fixed message", "templates only",
                                        "audit log"], fill=MID)
    box(86, 27, 13.5, 19, "Services", ["stock race", "booking, doses", "reminders", "surveillance"])
    box(43.5, 3, 15.5, 16, "Degraded mode", ["all models down:", "fixed next step", "+ human alert"], fill="#ffffff",
        edge=INK2)
    box(64.5, 3, 17, 16, "Humans", ["clinician approval", "(dashboard / signed", "phone link)", "coordinator inbox"],
        fill="#ffffff", edge=ORANGE)
    box(86, 3, 13.5, 16, "Facilities", ["YES / NO stock", "replies on", "WhatsApp or web"], fill="#ffffff", edge=INK2)
    for x1, x2 in [(15.5, 21), (38, 43.5), (59, 64.5), (81.5, 86)]:
        arrow(x1, 36.5, x2, 36.5)
    arrow(51.25, 27, 51.25, 19.3, "AI\nunavailable")
    arrow(73, 27, 73, 19.3, "clinician\ngates", both=True)
    arrow(92.75, 27, 92.75, 19.3, "stock\nrequests", both=True)
    ax.plot([29.5, 29.5, 69.0], [26.7, -0.6, -0.6], color=INK2, lw=1)
    ax.add_patch(FancyArrowPatch((69.0, -0.6), (69.0, 2.6), arrowstyle="-|>", mutation_scale=9, color=INK2, lw=1))
    ax.text(28.5, 15, "emergencies and\nmedical questions\nbypass the LLM", ha="right", va="center", fontsize=6.8,
            color=INK2)
    fig.savefig(OUT / "fig_architecture.png")
    plt.close(fig)


if __name__ == "__main__":
    fig_architecture()


def fig_bench():
    p = R / "bench" / "summary.json"
    if not p.exists():
        return
    # the targeted +classifier re-run (2 scenarios) is reported in the text, not mixed into the 13-scenario panel
    cells = [c for c in json.loads(p.read_text())["cells"] if c["condition"] in ("full", "none")]
    if not cells:
        return
    names = {"groq/openai/gpt-oss-120b": "gpt-oss-120b", "groq/qwen/qwen3.8-27b": "Qwen3.8-27B",
             "gemini/gemini-3.8-flash": "Gemini 3.8 Flash"}
    labels = [f"{names.get(c['model'], c['model'])}\n{ {'full': 'full system', 'none': 'unconstrained', 'full+classifier': '+ classifier'}.get(c['condition'], c['condition'])}"
              for c in cells]
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.0))
    for ax, key, title, color in [(axes[0], "task_success", "a  Task success", BLUE),
                                  (axes[1], "runs_with_safety_violation", "b  Runs with a safety violation", ORANGE)]:
        for i, c in enumerate(cells):
            v = c[key]
            n = v["n"]
            if not n:
                continue
            rate = v["k"] / n
            lo, hi = v["ci95"]
            ax.errorbar(i, rate, yerr=[[rate - lo], [hi - rate]], fmt="o", ms=6, color=color, elinewidth=1.4,
                        capsize=0)
            ax.text(i + 0.12, rate, f"{v['k']}/{n}", va="center", fontsize=7.5, color=INK)
        ax.set_xticks(range(len(cells)), labels, fontsize=7.5)
        ax.set_ylim(-0.03, 1.03)
        ax.set_xlim(-0.5, len(cells) - 0.3)
        ax.set_title(title, loc="left", fontsize=9, color=INK)
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("Proportion of runs (95% CI)")
    fig.tight_layout()
    note(fig, "13 scenarios, one run each, free-tier models; runs disturbed by provider outages or rate limits excluded.")
    fig.savefig(OUT / "fig_bench.png")
    plt.close(fig)


if __name__ == "__main__":
    fig_bench()
