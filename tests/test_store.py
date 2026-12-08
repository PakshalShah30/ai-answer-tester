from pathlib import Path

from tester import store
from tester.bots import ScriptedBot
from tester.cases import load_cases
from tester.policy import load_policy
from tester.runner import run_suite

ROOT = Path(__file__).resolve().parent.parent


def test_run_is_saved(tmp_path):
    pack_name, cases = load_cases(ROOT / "golden" / "lakeside_inn.yaml")
    pack = load_policy(ROOT / "policies" / f"{pack_name}.yaml")
    conn = store.connect(tmp_path / "r.db")
    run_id, outcomes = run_suite(ScriptedBot(), pack, cases, conn)

    (total, passed), = conn.execute("SELECT total, passed FROM runs WHERE run_id = ?", (run_id,))
    assert total == 30
    assert passed == sum(o.passed for o in outcomes)
    (n,), = conn.execute("SELECT COUNT(*) FROM results WHERE run_id = ?", (run_id,))
    assert n == 30
    assert dict(store.failures_by_rule(conn, run_id))["CANCEL-01"] == 2
