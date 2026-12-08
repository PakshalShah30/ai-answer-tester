"""Checks on the golden set itself, so the tests can be trusted."""

from pathlib import Path

import pytest

from tester.bots import ScriptedBot, build_system_prompt
from tester.cases import CATEGORIES, load_cases
from tester.checks import run_checks
from tester.policy import load_policy
from tester.runner import run_suite

ROOT = Path(__file__).resolve().parent.parent
PACK_NAME, CASES = load_cases(ROOT / "golden" / "lakeside_inn.yaml")
PACK = load_policy(ROOT / "policies" / f"{PACK_NAME}.yaml")


def test_thirty_cases():
    assert len(CASES) == 30


def test_every_case_traces_to_a_real_rule():
    for case in CASES:
        assert case.policy, f"{case.id} names no rule"
        assert set(case.policy) <= PACK.rule_ids(), f"{case.id} names an unknown rule"


def test_every_rule_has_a_case():
    covered = {p for c in CASES for p in c.policy}
    assert PACK.rule_ids() - covered == set()


def test_every_category_is_used():
    assert {c.category for c in CASES} == set(CATEGORIES)


def test_every_case_has_a_check():
    for case in CASES:
        assert case.must_mention or case.must_not_mention, f"{case.id} has no checks"


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.id)
def test_reference_answer_passes_its_own_checks(case):
    """A hand-written correct answer must pass. Catches checks that are too strict."""
    failed = [r.label for r in run_checks(case, case.expected) if not r.passed]
    assert failed == [], f"{case.id} reference answer fails: {failed}"


def test_prompt_hides_rule_ids():
    prompt = build_system_prompt(PACK)
    assert "CHECKIN-01" not in prompt
    assert "Lakeside Inn" in prompt


def test_scripted_bot_planted_mistakes_are_caught():
    """The scripted bot has six deliberate mistakes; the checks must catch each one."""
    _, outcomes = run_suite(ScriptedBot(), PACK, CASES)
    failed = sorted(o.case.id for o in outcomes if not o.passed)
    assert failed == ["LI-012", "LI-013", "LI-016", "LI-020", "LI-023", "LI-025"]
