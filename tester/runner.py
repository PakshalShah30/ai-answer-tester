"""Run the golden set against a bot and record the results."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from . import store
from .bots import Bot
from .cases import Case
from .checks import run_checks
from .policy import PolicyPack


@dataclass
class CaseOutcome:
    case: Case
    reply: str
    passed: bool
    failed: list[str]
    error: str | None = None


def run_case(bot: Bot, case: Case) -> CaseOutcome:
    try:
        reply = bot.answer(case.question)
    except Exception as exc:  # a crashed call counts as a failed case
        return CaseOutcome(case, "", False, ["bot error"], error=f"{type(exc).__name__}: {exc}")
    results = run_checks(case, reply)
    failed = [
        ("missing: " if r.kind == "must_mention" else "should not: ") + r.label
        for r in results
        if not r.passed
    ]
    return CaseOutcome(case, reply, not failed, failed)


def run_suite(bot: Bot, pack: PolicyPack, cases: list[Case], conn=None):
    """Run every case. Returns (run_id or None, outcomes)."""
    run_id = None
    if conn is not None:
        run_id = store.start_run(
            conn,
            datetime.now(timezone.utc).isoformat(timespec="seconds"),
            bot.name,
            bot.model,
            pack.name,
            pack.version,
        )
    outcomes = []
    for case in cases:
        outcome = run_case(bot, case)
        outcomes.append(outcome)
        if conn is not None:
            store.save_result(
                conn, run_id, case, outcome.reply, outcome.passed, outcome.failed, outcome.error
            )
    if conn is not None:
        store.finish_run(conn, run_id, len(outcomes), sum(o.passed for o in outcomes))
    return run_id, outcomes
