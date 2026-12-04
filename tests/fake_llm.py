"""Test double for the LLM: returns scripted tool calls so the REAL orchestrator loop, tools, guards and
services can be tested offline and deterministically. Used only by tests; production always calls a real model."""
import json
from types import SimpleNamespace


def call(name: str, **args):
    return name, args


class FakeLLM:
    """Each queued step is a function(messages) -> list of (tool_name, args) or [] to end the turn."""

    def __init__(self):
        self.steps = []
        self.calls = 0

    def then(self, fn):
        self.steps.append(fn)
        return self

    async def chat(self, messages, tools):
        self.calls += 1
        if not self.steps:
            return SimpleNamespace(content=None, tool_calls=None), "fake/llm"
        planned = self.steps.pop(0)(messages)
        if not planned:
            return SimpleNamespace(content=None, tool_calls=None), "fake/llm"
        tcs = []
        for i, (name, args) in enumerate(planned):
            args = {**args, "reason": args.get("reason", f"test step {name}")}
            fn = SimpleNamespace(name=name, arguments=json.dumps(args))
            tc_id = f"call_{self.calls}_{i}"
            tcs.append(SimpleNamespace(id=tc_id, function=fn, model_dump=lambda exclude_none=True, _id=tc_id, _fn=fn: {
                "id": _id, "type": "function", "function": {"name": _fn.name, "arguments": _fn.arguments}}))
        return SimpleNamespace(content="Plan: test step", tool_calls=tcs), "fake/llm"


def last_tool_result(messages) -> dict:
    for m in reversed(messages):
        if isinstance(m, dict) and m.get("role") == "tool":
            return json.loads(m["content"])
    return {}
