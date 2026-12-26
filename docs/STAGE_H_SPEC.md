# STAGE H SPEC: hop necessity (commit before the run)
Why: the leakage audit shows the clean answer was AVAILABLE elsewhere, not that the hop was unnecessary. Removal is the missing control.
Method: the 41 Stage C questions. Remove hop h's supporting paragraph; a hop is NEEDED if the agent then loses the correct answer. Join with the existing Stage C corruption outcomes.
Control: remove one non-supporting paragraph the clean run read. Loss above 0.15 = the agent breaks under any removal, so no claim (CONTROL-FAIL).
Claim tested: raw recovery at hops 1-2 (0.79 in Stage C) overstates recovery at hops the agent needs.
SUPPORTED iff >= 15 needed hop-1/2 cells, control passes, and the 95% interval of (raw - needed-only) is above 0. Cluster = questions sharing a supporting paragraph.
Fewer than 15 needed cells: UNDERPOWERED; one extension (Stage C to --n 300, then Stage H) is allowed, no more.
Limits: removal and corruption use the same model, so their outcomes are correlated; this is a benchmark-validity measurement, not a new diagnoser. Removal tests of multi-hop shortcuts are not new and prior work must be cited.

## Prior work and novelty (1 search round, 2026-12-26; abstract and snippets read, full text NOT yet read)
- REALHOP (2609.36984) already measures hop necessity by removing one supporting paragraph, with a matched control, and reports panel-mean necessity of 16.6-27.4% on MuSiQue, HotpotQA and 2Wiki. So the removal test is NOT our contribution: cite it, and present ours as a small-scale reproduction for a retrieval agent. DiRe is the earlier shortcut test it cites.
- Possible contribution: joining necessity with fault-injection outcomes, i.e. how much of the "recovery" reported by failure-attribution benchmarks sits at hops the agent never needed. PARTIALLY SUPPORTED: not found in this round; read REALHOP in full before claiming it.
