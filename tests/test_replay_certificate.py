import importlib.util
from pathlib import Path

from rsets.llm import Gen
from test_c1 import make_q

spec = importlib.util.spec_from_file_location("rc", Path(__file__).resolve().parents[1] / "scripts" / "replay_certificate.py")
rc = importlib.util.module_from_spec(spec); spec.loader.exec_module(rc)


class Echo:
    def chat(self, messages, max_tokens=60, **o):
        return Gen(text=str(hash(messages[1]["content"]) % 7), completion_tokens=1)


def test_prompts_and_passes_and_compare():
    qs = [make_q(i) for i in range(3)]
    pr = rc.build_prompts(qs, 3)
    assert len(pr) == 12
    a, _ = rc.run_pass(Echo(), pr, False, 1)
    b, order = rc.run_pass(Echo(), pr, True, 4)
    assert a == b and order != list(pr)
    assert rc.compare({"r1": a, "r2": b})["verdict"] == "CERTIFIED-EXACT"
    c = dict(b); k = next(iter(c)); c[k] = "different"
    r = rc.compare({"r1": a, "r2": c})
    assert r["verdict"] == "NOT-CERTIFIED" and abs(r["identical_in_all_runs"] - 11 / 12) < 1e-9
