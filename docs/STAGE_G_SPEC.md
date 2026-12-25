# STAGE G SPEC: branch-complete fault injection (commit before the run)
Question: is the reported "recovery" from early-hop faults real, or does it appear because the injected fault leads nowhere?
Method: a1 -> a2 -> a3 is the clean chain. A dead-end fault edits one supporting paragraph (b1 for a1), as in Stage C. A branch-complete fault makes the same edit in a pool that also holds B2 (b1 -> b2) and B3 (b2 -> y). An agent that follows the fault can now reach y.
Design: paired within question, 8 conditions = {dead, branch} x {control, fault at hop 1, 2, 3}. B2 and B3 are identical in the control and at every fault site.
Swaps: names share a MuSiQue relation with the answer; numbers, years and dates share kind and question word; otherwise the question is skipped.
Valid question: linear chain, closed-book wrong, both controls correct, no supporting paragraph shared with an accepted question.
Outcomes: failed; adopted (answer = y); for survivors unexposed / leak / exposed.
G1 = failure rate branch - dead, mean of hops 1 and 2. G2 = the same for adoption. Question-level bootstrap, 10,000 resamples.
Pilot (15 valid): GO iff G1 >= +0.20 and G2 > 0. Otherwise STOP: no method claim, report the leakage audit only.
Full run (>= 40 valid): SUPPORTED iff both 95% intervals are above 0.
After SUPPORTED: rerun coverage, the three LLM judges and frozen-hop repair on both arms; test whether their ranking changes. Separate spec first.
Limits: questions where the branch alone breaks the agent are excluded (count reported); edits are string substitutions, so some paragraphs read oddly; one model, one dataset.

## Novelty (two search rounds, 2026-12-25): PARTIALLY SUPPORTED
- AgenticRAG-FP (2608.20627) reports content-fault recovery 0.71 / 0.70 / 0.27 by depth, does not test the cause, and lists persistent corpus corruption and matched-question depth analysis as future work. Stage G does both. Its faults edit the trajectory copy, ours edit the pool, so our leakage rates do not transfer to it directly.
- Must cite: 2607.17535 (salience attack, self-consistent wrong chains), InceptionRAG 2609.16818 and LogicPoison 2604.02954 (multi-hop poisoning), CofCA 2402.11924 (counterfactual multi-hop QA), SeedRG 2605.08838 (benchmark leakage). They attack or build QA sets; none found here pairs dead-end with branch-complete faults to test failure-attribution benchmarks. Read them in full before claiming this.
