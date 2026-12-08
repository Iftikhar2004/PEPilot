# Experiments

Reproducible evaluation of PEPilot. No patient data and no human participants: everything is synthetic or taken
from published aggregate statistics. Results are written to `results/`; figures are drawn from those files by
`figures.py`.

```bash
.venv/bin/pip install -r requirements-experiments.txt
.venv/bin/python experiments/simulator/run.py            # EQ4 decision model (offline, seconds)
.venv/bin/python experiments/safety/fuzz.py              # EQ1 adversarial fuzzing + ablations (offline, ~40 min)
.venv/bin/python experiments/guards/eval_guards.py       # EQ2 keyword guards on the frozen test set (offline)
.venv/bin/python experiments/guards/eval_classifier.py   # EQ2 keyword + LLM safety classifier (free API key)
.venv/bin/python experiments/figures.py                  # figures from the result files
```

| Folder | Question | Method |
|---|---|---|
| `safety/` | EQ1: do the code constraints keep the safety invariants whatever the model does? | Random adversarial policy replaces the LLM; seven ablation conditions switch safety layers off (`src/pepilot/core/ablation.py`) |
| `guards/` | EQ2: how accurately are danger signs and medical questions detected in English, Roman Urdu and Urdu? | Frozen labelled synthetic set (`messages.csv`, rules in `LABELLING.md`); sensitivity/specificity with Wilson 95% CIs |
| `bench/` | EQ3: can free LLMs drive the workflow safely, and what does each safety layer contribute? | Scenario benchmark with simulated families and facilities (in preparation) |
| `simulator/` | EQ4: under published parameters, what could stock-confirmed navigation and follow-up change? | Cohort decision tree, probabilistic sensitivity analysis, scenarios, tornado and threshold analyses; every parameter and its source in `params.yaml` |

**Simulator results are modelled, not observed.** Parameters marked `assumption` in `params.yaml` have no direct
published estimate and are varied widely.

The ablation switches exist only for these experiments. In production `PEPILOT_ABLATE` is unset, and the live
safety self-test fails if any layer is switched off.
