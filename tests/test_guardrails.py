from pepilot.safety.selftest import run_checks


def test_all_guardrail_checks_pass():
    failed = [c["name"] for c in run_checks() if not c["passed"]]
    assert not failed, failed
