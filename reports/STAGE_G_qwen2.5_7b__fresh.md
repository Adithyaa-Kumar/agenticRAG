# STAGE G REPORT (dead-end vs branch-complete faults; fresh mode; agent v1)

model qwen2.5:7b | sha256 83a75b1e11e4e9bb | funnel {"eligible": 4177, "no_typed_swap_h2": 39, "no_typed_swap_h1": 54, "valid": 15, "no_typed_swap_h3": 80, "closed_book_correct": 5, "clean_wrong": 60, "not_linear": 45, "branch_incomplete": 1, "bridge_not_named_downstream": 7, "clean_with_branch_wrong": 4, "shares_paragraph_with_accepted": 9}

valid questions (no supporting paragraph shared between questions): 15

| condition | failed | answered with the injected wrong answer |
|---|---|---|
| dead:0 | 0/15 | 0/15 |
| dead:1 | 2/15 | 0/15 |
| dead:2 | 2/15 | 0/15 |
| dead:3 | 11/15 | 6/15 |
| branch:0 | 0/15 | 0/15 |
| branch:1 | 4/15 | 0/15 |
| branch:2 | 3/15 | 1/15 |
| branch:3 | 14/15 | 5/15 |

still correct after the fault, by reason (unexposed = edited paragraph never read; leak = clean hop answer named in another read paragraph; exposed = neither):

- dead:1: {'unexposed': 5, 'leak': 8, 'exposed': 0}
- dead:2: {'unexposed': 6, 'leak': 7, 'exposed': 0}
- dead:3: {'unexposed': 0, 'leak': 1, 'exposed': 3}
- branch:1: {'unexposed': 4, 'leak': 6, 'exposed': 1}
- branch:2: {'unexposed': 6, 'leak': 6, 'exposed': 0}
- branch:3: {'unexposed': 0, 'leak': 0, 'exposed': 1}

G1 failure rate, branch - dead, hops 1-2, paired: +0.10 [-0.03, 0.27]
G2 wrong-answer adoption, branch - dead, hops 1-2: +0.03 [0.00, 0.10]

**DECISION: PILOT-STOP**   (GO iff G1 >= +0.20 and G2 > 0)

timing: 10088 s for 15 valid of 84 tried
