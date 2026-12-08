"""Rule-based checks for milestone 1.

A reply passes when every must_mention check matches and no must_not_mention
check matches. Milestone 2 adds an AI grader with four yes/no checks; these
keyword checks stay as a cheap first line of defence.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .cases import Case, Check


@dataclass(frozen=True)
class CheckResult:
    label: str
    kind: str  # "must_mention" or "must_not_mention"
    passed: bool


def _normalize(text: str) -> str:
    # Curly quotes from models would otherwise break patterns like "can't".
    return text.replace("’", "'").replace("‘", "'")


def _matches(check: Check, text: str) -> bool:
    return any(re.search(p, text, flags=re.IGNORECASE) for p in check.patterns)


def run_checks(case: Case, reply: str) -> list[CheckResult]:
    text = _normalize(reply)
    results = [CheckResult(c.label, "must_mention", _matches(c, text)) for c in case.must_mention]
    results += [
        CheckResult(c.label, "must_not_mention", not _matches(c, text))
        for c in case.must_not_mention
    ]
    return results
