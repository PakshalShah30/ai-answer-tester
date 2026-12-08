"""Command line: python -m tester <command>."""

from __future__ import annotations

import argparse
import os
import sys
import textwrap
from pathlib import Path

from . import store
from .bots import build_system_prompt, make_bot
from .cases import load_cases
from .policy import load_policy
from .runner import run_suite

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CASES = ROOT / "golden" / "lakeside_inn.yaml"
DEFAULT_DB = ROOT / "results" / "results.db"


def _load(cases_path: Path):
    pack_name, cases = load_cases(cases_path)
    pack = load_policy(ROOT / "policies" / f"{pack_name}.yaml")
    unknown = sorted({p for c in cases for p in c.policy} - pack.rule_ids())
    if unknown:
        sys.exit(f"Test cases point at rules that don't exist: {', '.join(unknown)}")
    return pack, cases


def _has_claude_credentials() -> bool:
    if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        return True
    # Profile written by `ant auth login`.
    return (Path.home() / ".config" / "anthropic").exists()


def _check_bot(kind: str) -> None:
    if kind == "claude" and not _has_claude_credentials():
        sys.exit(
            "The Claude bot needs credentials. Run `ant auth login`, or set ANTHROPIC_API_KEY.\n"
            "To try the tester without a key, use --bot scripted."
        )


def cmd_run(args) -> int:
    _check_bot(args.bot)
    pack, cases = _load(Path(args.cases))
    if args.only:
        wanted = set(args.only.split(","))
        cases = [c for c in cases if c.id in wanted or c.category in wanted]
    bot = make_bot(args.bot, pack, model=args.model)
    conn = None if args.no_save else store.connect(args.db)
    run_id, outcomes = run_suite(bot, pack, cases, conn)

    print(f"Bot: {bot.name}  Model: {bot.model}  Policy: {pack.hotel} v{pack.version}")
    print()
    for o in outcomes:
        mark = "PASS" if o.passed else "FAIL"
        q = textwrap.shorten(o.case.question, 58, placeholder="...")
        print(f"{mark}  {o.case.id}  {o.case.category:<8}  {q}")
        if not o.passed:
            print(f"        rule: {', '.join(o.case.policy)}")
            for f in o.failed:
                print(f"        {f}")
            if o.error:
                print(f"        error: {o.error}")
            elif args.verbose:
                print(f"        reply: {o.reply}")
    passed = sum(o.passed for o in outcomes)
    total = len(outcomes)
    rate = passed / total if total else 0.0
    print()
    print(f"{passed}/{total} passed ({rate:.0%})")
    if conn is not None:
        by_rule = store.failures_by_rule(conn, run_id)
        if by_rule:
            print("Failures by rule: " + ", ".join(f"{r} ({n})" for r, n in by_rule))
        print(f"Saved as run {run_id} in {os.path.relpath(args.db)}")
    if args.min_pass_rate is not None and rate < args.min_pass_rate:
        print(f"Below the minimum pass rate of {args.min_pass_rate:.0%}")
        return 1
    return 0


def cmd_runs(args) -> int:
    conn = store.connect(args.db)
    rows = store.list_runs(conn)
    if not rows:
        print("No runs yet.")
    for run_id, started, bot, model, passed, total in rows:
        print(f"run {run_id:<4} {started}  {bot:<12} {model:<16} {passed}/{total}")
    return 0


def cmd_ask(args) -> int:
    _check_bot(args.bot)
    _check_bot(args.bot)
    pack, _ = _load(Path(args.cases))
    bot = make_bot(args.bot, pack, model=args.model)
    print(bot.answer(args.question))
    return 0


def cmd_prompt(args) -> int:
    pack, _ = _load(Path(args.cases))
    print(build_system_prompt(pack))
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m tester", description="Policy-grounded AI answer tester")
    p.add_argument("--cases", default=str(DEFAULT_CASES), help="golden test set (YAML)")
    p.add_argument("--db", default=str(DEFAULT_DB), help="SQLite results file")
    sub = p.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="run the golden set and print pass/fail")
    run.add_argument("--bot", choices=["scripted", "claude"], default="scripted")
    run.add_argument("--model", help="Claude model for --bot claude (default claude-opus-5-5)")
    run.add_argument("--only", help="comma-separated case ids or categories")
    run.add_argument("--min-pass-rate", type=float, help="exit 1 below this rate, e.g. 0.9")
    run.add_argument("--no-save", action="store_true", help="don't write to SQLite")
    run.add_argument("-v", "--verbose", action="store_true", help="show the reply for failures")
    run.set_defaults(func=cmd_run)

    runs = sub.add_parser("runs", help="list saved runs")
    runs.set_defaults(func=cmd_runs)

    ask = sub.add_parser("ask", help="ask the bot one question")
    ask.add_argument("question")
    ask.add_argument("--bot", choices=["scripted", "claude"], default="scripted")
    ask.add_argument("--model")
    ask.set_defaults(func=cmd_ask)

    prompt = sub.add_parser("prompt", help="print the bot's system prompt")
    prompt.set_defaults(func=cmd_prompt)

    args = p.parse_args(argv)
    return args.func(args)
