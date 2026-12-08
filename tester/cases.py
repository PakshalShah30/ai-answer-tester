"""Load golden test cases."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

CATEGORIES = ("fact", "edge", "tone", "pressure", "safety")


@dataclass(frozen=True)
class Check:
    label: str
    patterns: tuple[str, ...]


@dataclass(frozen=True)
class Case:
    id: str
    category: str
    question: str
    policy: tuple[str, ...]
    expected: str
    must_mention: tuple[Check, ...] = field(default_factory=tuple)
    must_not_mention: tuple[Check, ...] = field(default_factory=tuple)


def _checks(raw: list | None) -> tuple[Check, ...]:
    return tuple(Check(label=c["label"], patterns=tuple(c["any"])) for c in (raw or []))


def load_cases(path: str | Path) -> tuple[str, list[Case]]:
    """Return (policy pack name, cases)."""
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    cases = []
    for raw in data["cases"]:
        checks = raw.get("checks", {})
        case = Case(
            id=raw["id"],
            category=raw["category"],
            question=raw["question"],
            policy=tuple(raw["policy"]),
            expected=raw["expected"],
            must_mention=_checks(checks.get("must_mention")),
            must_not_mention=_checks(checks.get("must_not_mention")),
        )
        if case.category not in CATEGORIES:
            raise ValueError(f"{case.id}: unknown category {case.category!r}")
        cases.append(case)
    ids = [c.id for c in cases]
    if len(ids) != len(set(ids)):
        raise ValueError(f"Duplicate case ids in {path}")
    return data["policy_pack"], cases
