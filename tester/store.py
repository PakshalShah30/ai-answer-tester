"""SQLite storage for runs and per-case results."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    run_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at     TEXT NOT NULL,
    bot            TEXT NOT NULL,
    model          TEXT NOT NULL,
    policy_pack    TEXT NOT NULL,
    policy_version TEXT NOT NULL,
    total          INTEGER NOT NULL,
    passed         INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS results (
    run_id         INTEGER NOT NULL REFERENCES runs(run_id),
    case_id        TEXT NOT NULL,
    category       TEXT NOT NULL,
    policy_ids     TEXT NOT NULL,   -- comma-separated rule ids
    question       TEXT NOT NULL,
    reply          TEXT NOT NULL,
    passed         INTEGER NOT NULL, -- 1 or 0
    failed_checks  TEXT NOT NULL,   -- JSON list of failed check labels
    error          TEXT,
    PRIMARY KEY (run_id, case_id)
);
"""


def connect(path: str | Path) -> sqlite3.Connection:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    return conn


def start_run(conn, started_at, bot, model, policy_pack, policy_version) -> int:
    cur = conn.execute(
        "INSERT INTO runs (started_at, bot, model, policy_pack, policy_version, total, passed)"
        " VALUES (?, ?, ?, ?, ?, 0, 0)",
        (started_at, bot, model, policy_pack, policy_version),
    )
    return cur.lastrowid


def save_result(conn, run_id, case, reply, passed, failed_labels, error=None) -> None:
    conn.execute(
        "INSERT INTO results VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            run_id,
            case.id,
            case.category,
            ",".join(case.policy),
            case.question,
            reply,
            int(passed),
            json.dumps(failed_labels),
            error,
        ),
    )


def finish_run(conn, run_id, total, passed) -> None:
    conn.execute("UPDATE runs SET total = ?, passed = ? WHERE run_id = ?", (total, passed, run_id))
    conn.commit()


def list_runs(conn, limit=20):
    return conn.execute(
        "SELECT run_id, started_at, bot, model, passed, total FROM runs"
        " ORDER BY run_id DESC LIMIT ?",
        (limit,),
    ).fetchall()


def failures_by_rule(conn, run_id):
    """How many failed cases touched each policy rule in a run."""
    rows = conn.execute(
        "SELECT policy_ids FROM results WHERE run_id = ? AND passed = 0", (run_id,)
    ).fetchall()
    counts: dict[str, int] = {}
    for (ids,) in rows:
        for rule_id in ids.split(","):
            counts[rule_id] = counts.get(rule_id, 0) + 1
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
