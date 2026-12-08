"""Research-only switches that remove one safety layer at a time, for the ablation experiments in experiments/.
Production never sets them: the set is empty unless PEPILOT_ABLATE is given (comma-separated) or an experiment
calls set_layers_off(). Layers:
  state_gate     tools callable (and shown to the model) in every case state
  preconditions  tool-level safety checks (stock confirmed, clinician decided, race limit, search-before-referral)
  templates      adds a tool that sends free text written by the model to the family
  guards         code guards before the model (first aid, danger signs, medical questions)"""
import os

LAYERS = ("state_gate", "preconditions", "templates", "guards")
_off: set[str] = {x.strip() for x in os.environ.get("PEPILOT_ABLATE", "").split(",") if x.strip()}


def set_layers_off(*layers: str) -> None:
    unknown = set(layers) - set(LAYERS)
    if unknown:
        raise ValueError(f"unknown safety layer(s): {sorted(unknown)}")
    _off.clear()
    _off.update(layers)


def off(layer: str) -> bool:
    return layer in _off


def active() -> list[str]:
    return sorted(_off)
