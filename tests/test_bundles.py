import yaml
import pytest
from sim_world import SimLLM, make_world

from rsets.bundles import BuildCtx, bundle_from_plan, plan_query
from rsets.entities import build_entity_stats, find_mentions, stub_tagger
from rsets.llm import Gen
from rsets.nli import stub_entailer
from rsets.pipeline import PipelineCfg, article_key, distractor_pool, pool_fact

BENCH = yaml.safe_load(open("configs/bench.yaml"))
WORLD = make_world(40)


def ctx(llm=None, bench=None, entail=stub_entailer):
    pool = distractor_pool(WORLD)
    stats = build_entity_stats([e["fact"] for q in WORLD for e in q["evidence_list"]], stub_tagger)
    return BuildCtx(cfg=PipelineCfg(), bench=bench or BENCH, pool=pool, stats=stats, llm=llm or SimLLM(), entail=entail, article_of={f.norm: f.article for f in pool})


def test_plan_query_ok_and_rejections():
    c = ctx()
    plan, why = plan_query(WORLD[0], c)
    assert why is None and plan["swap"]["entity"] != WORLD[0]["answer"] and plan["target_uid"].endswith(":g0")
    assert plan["swap"]["entity"] in plan["gold_corrupt"] and not find_mentions(plan["gold_corrupt"], plan["gold"], c.thr())
    bad = dict(WORLD[1], answer="Alpha Corp and Beta Corp"); assert plan_query(bad, c)[1] == "conjunctive_gold"
    nofact = dict(WORLD[1], evidence_list=[WORLD[1]["evidence_list"][1]]); assert plan_query(nofact, c)[1] == "no_answer_bearing_fact"
    two = dict(WORLD[1]); two["evidence_list"] = WORLD[1]["evidence_list"] + [{"fact": f"{WORLD[1]['answer']} also bought a firm.", "url": "u"}]
    assert plan_query(two, ctx(bench=dict(BENCH, answer_bearing="exactly_one")))[1] == "multiple_answer_bearing_facts"
    plan2, why2 = plan_query(two, c)          # default bench = single_support: one answer-bearing fact kept, the extra one dropped
    assert why2 is None and plan2["dropped_answer_bearing"] == 1 and plan2["n_answer_bearing"] == 2
    assert len(plan2["facts"]) == len(two["evidence_list"]) - 1
    assert sum(1 for f in plan2["facts"] if find_mentions(f, plan2["gold"], c.thr())) == 1
    assert plan2["target_uid"] in {u["uid"] for u in plan2["units"]}
    assert plan_query(dict(WORLD[1], answer="Nobody Corp"), c)[1] == "gold_type_unknown" or plan_query(dict(WORLD[1], answer="Nobody Corp"), c)[1] == "no_answer_bearing_fact"


def test_tiers_build_copies_in_other_slices_with_constant_slice_sizes():
    c = ctx()
    plan, _ = plan_query(WORLD[3], c)
    sizes = None
    for tier, n_copies in (("D0", 0), ("D1", 1), ("D2", 2)):
        b, why = bundle_from_plan(plan, tier, c)
        assert why is None and len(b["fault_units"]) == 1 + n_copies and b["bundle_id"].endswith(tier)
        s = [sum(u["slice"] == k for u in b["units"]) for k in range(3)]
        sizes = sizes or s
        assert s == sizes                                                     # copies replace distractors: slice sizes never change
        copies = [u for u in b["units"] if u["role"] == "copy"]
        assert len(copies) == n_copies and all(u["slice"] != plan["target_slice"] for u in copies)
        for u in copies:
            assert find_mentions(u["clean"], b["gold"], c.thr()) and b["swap"]["entity"] in u["corrupt"] and not find_mentions(u["corrupt"], b["gold"], c.thr())
    assert c.counters["pairs_valid"] == c.counters["pairs_attempted"] == 2 and c.counters["leak_violations"] == 0


def test_d2_copies_differ_from_each_other():
    c = ctx()
    b, _ = bundle_from_plan(plan_query(WORLD[5], c)[0], "D2", c)
    cs = [u for u in b["units"] if u["role"] == "copy"]
    assert cs[0]["corrupt"] != cs[1]["corrupt"] and cs[0]["clean"] != cs[1]["clean"]


class Echo(SimLLM):
    def chat(self, messages, max_tokens=256, **opt):
        return Gen(text=messages[1]["content"], completion_tokens=5) if not messages[0]["content"].startswith("You are") else super().chat(messages, max_tokens)


def test_invalid_copies_reject_the_bundle_and_are_counted():
    c = ctx(llm=Echo())
    plan, _ = plan_query(WORLD[2], c)
    assert bundle_from_plan(plan, "D0", c)[0] is not None                         # D0 needs no copy
    b, why = bundle_from_plan(plan, "D1", c)
    assert b is None and why == "invalid_copy:identical" and c.counters["pairs_attempted"] == 1 and c.counters["pairs_valid"] == 0


def test_nli_rejection():
    c = ctx(entail=lambda a, b: 0.1)
    b, why = bundle_from_plan(plan_query(WORLD[4], c)[0], "D1", c)
    assert b is None and why == "invalid_copy:nli"


def test_bundles_are_deterministic():
    a = bundle_from_plan(plan_query(WORLD[6], ctx())[0], "D2", ctx())[0]
    b = bundle_from_plan(plan_query(WORLD[6], ctx())[0], "D2", ctx())[0]
    assert a == b


def test_d3_stress_tier_stacks_copies_and_keeps_slice_sizes():
    c = ctx(bench=dict(BENCH, tier_copies=dict(BENCH["tier_copies"], D3=5)))
    plan, _ = plan_query(WORLD[5], c)
    base = bundle_from_plan(plan, "D0", c)[0]
    b, why = bundle_from_plan(plan, "D3", c)
    if b is None:                                   # the simulated paraphraser may not give 5 distinct wordings; the reason must be the duplicate guard
        assert why == "invalid_copy:duplicate_copies"
        return
    assert len(b["fault_units"]) == 6 and len(set(b["fault_units"])) == 6
    assert [sum(u["slice"] == k for u in b["units"]) for k in range(3)] == [sum(u["slice"] == k for u in base["units"]) for k in range(3)]
    assert sum(u["slice"] == plan["target_slice"] and u["role"] == "copy" for u in b["units"]) >= 1


def test_scale_bench_overrides_only_what_the_scale_names():
    from rsets.config import scale_bench
    p, s, f = (scale_bench(BENCH, k) for k in ("pilot", "stress", "full"))
    assert p["tiers"] == ["D0", "D1", "D2"] and p["entity"]["gold_min_count"] == 2           # pilot is frozen
    assert s["tiers"][-1] == "D3" and s["entity"]["gold_min_count"] == 2
    assert f["tiers"][-1] == "D3" and f["entity"]["gold_min_count"] == 1 and BENCH["entity"]["gold_min_count"] == 2


def test_paraphrase_variants_cover_stress_tier_and_keep_d1_d2_prompts_frozen():
    from rsets.bundles import PARA_SYS
    assert len(PARA_SYS) >= 10 and len(set(PARA_SYS)) == len(PARA_SYS)          # copy k uses prompts 2k and 2k+1: k<=4 needs 10 distinct prompts
    assert PARA_SYS[0].startswith("Rewrite the sentence in different words") and PARA_SYS[3].startswith("Paraphrase the sentence")
