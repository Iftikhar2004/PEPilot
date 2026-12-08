"""Decision-analytic model of the path from a probable rabies exposure (patient seeks care) to a completed PEP course.

Strategies (see reserach methodology, EQ4):
  S0 usual care: go to the nearest facility; if it has no vaccine, give up or try the next one (up to `max_attempts`),
     then the referral hospital.
  S1 reminders only: S0 access + SMS/phone reminders during the course.
  S2 PEPilot: stock confirmed before travel (parallel requests to 3 facilities, up to 3 rounds, then referral),
     booking, reminders, missed-dose re-booking and optional escalation of money/transport barriers.

The model is a cohort decision tree evaluated in closed form, so every parameter draw gives exact expected values.
All functions accept scalars or NumPy arrays (one element per Monte-Carlo draw)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
COHORT = 10_000  # results are reported per 10,000 care-seekers with a probable rabies exposure


def load_params(path: Path = HERE / "params.yaml") -> dict:
    return yaml.safe_load(path.read_text())


def base_values(spec: dict) -> dict:
    return {k: float(v["base"] if "base" in v else v["value"]) for k, v in spec.items()}


def sample(spec: dict, n: int, rng: np.random.Generator) -> dict:
    """Draw n values of every parameter from its distribution."""
    out = {}
    for k, v in spec.items():
        d = v["dist"]
        if d == "fixed":
            out[k] = np.full(n, float(v["value"]))
        elif d == "uniform":
            out[k] = rng.uniform(v["low"], v["high"], n)
        elif d == "beta":
            m, sd = v["mean"], v["sd"]
            k_ = m * (1 - m) / sd ** 2 - 1
            out[k] = rng.beta(m * k_, (1 - m) * k_, n)
        elif d == "lognormal":
            mu = np.log(v["median"])
            sigma = (np.log(v["p97_5"]) - np.log(v["p2_5"])) / (2 * 1.959964)
            out[k] = rng.lognormal(mu, sigma, n)
        else:
            raise ValueError(f"unknown distribution {d} for {k}")
    return out


@dataclass
class Access:
    p_pep: object     # P(starting PEP)
    wasted: object    # expected trips that end without vaccine
    cost_units: object  # expected travel cost in units of one nearest-facility trip


def _usual_chain(s, g, attempts, s_ref, m_ref) -> Access:
    """Walk-in search: up to `attempts` facilities; after a stock-out the patient gives up with prob g; after the last
    failed facility (and not giving up) the patient goes to the referral hospital."""
    attempts = int(np.max(attempts)) if np.ndim(attempts) else int(attempts)
    f = s * (1 - g)  # fail and continue
    reach = 1.0
    p = wasted = trips = 0.0
    for _ in range(attempts):
        p = p + reach * (1 - s)
        wasted = wasted + reach * s
        trips = trips + reach
        reach = reach * f
    p = p + reach * (1 - s_ref)
    wasted = wasted + reach * s_ref
    trips = trips + reach * m_ref
    return Access(p, wasted, trips)


def access_usual(x: dict) -> Access:
    a = _usual_chain(x["stockout"], x["give_up"], x["max_attempts"], x["referral_stockout"],
                     x["referral_cost_multiplier"])
    return Access(a.p_pep * (1 - x["other_loss"]), a.wasted, a.cost_units)


def access_pepilot(x: dict) -> Access:
    s, n, e, g = x["stockout"], x["no_reply"], x["false_yes"], x["give_up"]
    k = int(np.max(x["facilities_per_race"]))
    races = int(np.max(x["max_races"]))
    confirm_one = (1 - s) * (1 - n)
    q = 1 - (1 - confirm_one) ** k          # P(at least one YES in a round)
    p_confirmed = 1 - (1 - q) ** races      # P(confirmed within the allowed rounds)
    # confirmed: one trip; with prob e the YES was wrong -> wasted trip, then the walk-in search for the rest
    rest = _usual_chain(s, g, max(int(np.max(x["max_attempts"])) - 1, 0), x["referral_stockout"],
                        x["referral_cost_multiplier"])
    p_conf_path = (1 - e) + e * (1 - g) * rest.p_pep
    wasted_conf = e * (1 + (1 - g) * rest.wasted)
    trips_conf = 1 + e * (1 - g) * rest.cost_units
    # nobody confirmed -> referral hospital
    s_ref, m_ref = x["referral_stockout"], x["referral_cost_multiplier"]
    p = p_confirmed * p_conf_path + (1 - p_confirmed) * (1 - s_ref)
    wasted = p_confirmed * wasted_conf + (1 - p_confirmed) * s_ref
    trips = p_confirmed * trips_conf + (1 - p_confirmed) * m_ref
    return Access(p * (1 - x["other_loss"]), wasted, trips)


def _logit(p):
    return np.log(p / (1 - p))


def _expit(z):
    return 1 / (1 + np.exp(-z))


def completion(x: dict, strategy: str):
    c0 = x["completion_usual"]
    if strategy == "S0":
        return c0
    c1 = _expit(_logit(c0) + np.log(x["reminder_or"]))
    if strategy == "S1":
        return c1
    return c1 + x["escalation_effect"] * x["barrier_share"] * (1 - c1)


def evaluate(x: dict) -> dict:
    """Outcomes per COHORT care-seekers for every strategy. Returns {strategy: {outcome: value(s)}}."""
    res = {}
    for st in ("S0", "S1", "S2"):
        acc = access_pepilot(x) if st == "S2" else access_usual(x)
        comp = completion(x, st)
        res[st] = {
            "no_pep": COHORT * (1 - acc.p_pep),
            "started": COHORT * acc.p_pep,
            "wasted_trips": COHORT * acc.wasted,
            "travel_cost_usd": COHORT * acc.cost_units * x["trip_cost_usd"],
            "completed": COHORT * acc.p_pep * comp,
            "completion_given_start": comp,
            "deaths": COHORT * (1 - acc.p_pep) * x["p_rabies_no_pep"],
        }
    return res
