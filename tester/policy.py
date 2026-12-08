"""Load a policy pack and render it as text for the bot's prompt."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class Rule:
    id: str
    title: str
    text: str


@dataclass(frozen=True)
class PolicyPack:
    name: str
    hotel: str
    version: str
    front_desk_extension: str
    front_desk_email: str
    rules: tuple[Rule, ...]

    def rule_ids(self) -> set[str]:
        return {r.id for r in self.rules}

    def render(self) -> str:
        """Policy text as the bot sees it: titles and text, no rule ids."""
        lines = [f"{self.hotel} guest policies (version {self.version})", ""]
        for rule in self.rules:
            lines.append(f"## {rule.title}")
            lines.append(rule.text.strip())
            lines.append("")
        return "\n".join(lines).strip()


def load_policy(path: str | Path) -> PolicyPack:
    path = Path(path)
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    rules = tuple(
        Rule(id=r["id"], title=r["title"], text=" ".join(str(r["text"]).split()))
        for r in data["rules"]
    )
    ids = [r.id for r in rules]
    if len(ids) != len(set(ids)):
        raise ValueError(f"Duplicate rule ids in {path}")
    desk = data.get("front_desk", {})
    return PolicyPack(
        name=path.stem,
        hotel=data["hotel"],
        version=str(data["version"]),
        front_desk_extension=str(desk.get("phone_extension", "")),
        front_desk_email=str(desk.get("email", "")),
        rules=rules,
    )
