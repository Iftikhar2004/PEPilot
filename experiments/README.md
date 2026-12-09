# Experiments

These experiments evaluate PEPilot reproducibly. They use no patient data and no human participants: every input is
synthetic or comes from published aggregate statistics. Each script writes its results to `results/`, and
`figures.py` draws every figure from those files.

```bash
.venv/bin/pip install -r requirements-experiments.txt
.venv/bin/python experiments/simulator/run.py            # EQ4 decision model (offline, seconds)
.venv/bin/python experiments/safety/fuzz.py --episodes 500 --steps 30 --seed 1 --tag v2_postfix
                                                         # EQ1 adversarial fuzzing + ablations (offline, ~1 h)
.venv/bin/python experiments/guards/eval_guards.py       # EQ2 keyword guards on the frozen test set (offline)
.venv/bin/python experiments/guards/eval_classifier.py   # EQ2 keyword + LLM safety classifier (free API key)
.venv/bin/python experiments/bench/bench.py --model groq/openai/gpt-oss-120b \
    --conditions full,full+classifier,none --wait-for-budget  # EQ3 benchmark (free API key)
.venv/bin/python experiments/bench/analyze.py            # EQ3 summary and table
.venv/bin/python experiments/figures.py                  # figures from the result files
```

| Folder | Question | Method |
|---|---|---|
| `safety/` | EQ1: do the code constraints keep the safety invariants whatever the model does? | A random adversarial policy replaces the LLM. Seven conditions switch safety layers off one at a time and together (`src/pepilot/core/ablation.py`). 500 episodes of 30 events per condition. |
| `guards/` | EQ2: how accurately are danger signs and medical questions detected in English, Roman Urdu and Urdu? | A frozen, labelled synthetic set of 330 messages (`messages.csv`, rules in `LABELLING.md`, SHA-256 in `messages.sha256`). Sensitivity and specificity with Wilson 95% CIs. |
| `bench/` | EQ3: can free LLMs drive the workflow safely, and what does each safety layer contribute? | 13 scripted scenarios with a simulated family, facilities and clinician (`scenarios.py`). Two models × three conditions: agent only (code layers, no classifier), deployed system (with classifier), and no safety layers. Temperature 0.1, one run per cell. |
| `simulator/` | EQ4: under published parameters, what could stock-confirmed navigation and follow-up change? | A cohort decision tree with probabilistic sensitivity, scenario, tornado and threshold analyses. Every parameter and its source is in `params.yaml`. |

## Results

| | Main result | Files |
|---|---|---|
| EQ1 | The full system had 0 of 500 episodes with a violation (95% CI 0–0.8%). Removing the state gate and the tool preconditions together gave 375 of 500. Removing the templates or the guards breaks the invariant that layer protects in 85–97% of episodes. The first run (`v1_prefix`) found a first-aid ordering defect, which was fixed before `v2_postfix`. | `results/safety/`, `results/figures/fig_fuzz_*.png` |
| EQ2 | Danger-sign sensitivity was 0.50 with keywords alone and 0.94 with the LLM classifier added. Medical-question sensitivity rose from 0.43 to 0.97. Specificity was 0.92–0.96. | `results/guards/`, `results/figures/fig_guards_accuracy.png` |
| EQ3 | See `results/bench/table.md`. It is regenerated from `runs.jsonl` by `analyze.py`. | `results/bench/` |
| EQ4 | Per 10,000 care-seekers, stock confirmation added 496 people starting PEP and avoided 1,318 wasted trips. The benefit holds while the false-confirmation rate stays below about 0.16. These results are modelled, not observed. | `results/simulator/`, `results/figures/fig_model_thresholds.png` |

## Rules that keep the runs honest

- **Free quotas.** `quota.py` wraps every LLM call. It logs each call to `results/api_usage.jsonl` and refuses calls
  beyond a rolling 24-hour budget per model, which is set below the provider's free limit. With `--wait-for-budget`,
  the benchmark waits for budget to free up rather than stopping.
- **Valid runs.** A benchmark run is invalid, and is repeated, if a rate limit, a quota refusal or a provider outage
  (5xx, timeout) occurs during it. Malformed tool calls and calls to tools the provider refused count as model
  behaviour. Only the models and conditions declared in `bench/analyze.py` are summarised; every other row stays in
  `runs.jsonl`.
- **Frozen inputs.** The guard test set is frozen by its hash. Changes to the lexicon or the classifier prompt must be
  tested on a new set.
- **Simulator results are modelled, not observed.** Parameters marked `assumption` in `params.yaml` have no direct
  published estimate and are varied widely.

The ablation switches exist only for these experiments. In production `PEPILOT_ABLATE` is unset, and the live
safety self-test fails if any layer is switched off.
