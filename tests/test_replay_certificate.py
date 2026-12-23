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


def test_nonce_makes_prompts_prefix_unique_and_deterministic():
    qs = [make_q(i) for i in range(2)]
    pr = rc.build_prompts(qs, 2)
    n1, n2 = rc.add_nonce(pr), rc.add_nonce(pr)
    assert n1 == n2 and len({v[0]["content"][:16] for v in n1.values()}) == len(pr)
    assert all(v[0]["content"].endswith(pr[k][0]["content"]) for k, v in n1.items()) and all(v[1] == pr[k][1] for k, v in n1.items())


def test_certificate_diff_counts_kinds():
    spec2 = importlib.util.spec_from_file_location("cd", Path(__file__).resolve().parents[1] / "scripts" / "certificate_diff.py")
    cd = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(cd)
    ref = {"a:t1": "SEARCH: x y", "b:t1": "ANSWER: Paris", "c:final": "ANSWER: Rome"}
    oth = {"a:t1": "SEARCH: x  y.", "b:t1": "ANSWER: Lyon", "c:final": "ANSWER: Rome"}
    k = cd.diff(ref, oth)
    assert k["t1"]["exact_diff"] == 2 and k["t1"]["norm_diff"] == 1 and k["t1"]["parsed_diff"] == 2 and k["final"]["exact_diff"] == 0
