# PairRepair

**Title-Link Evidence Repair and Controlled Re-Evaluation of Plain and Agentic Multi-Hop RAG**

Adithyaa K and Harshita K, Vellore Institute of Technology, Chennai. Manuscript in preparation.

This repository holds the code, the rules written before each test, the saved model answers and the reports behind the paper. It covers two things:

1. **A controlled re-evaluation** of two published agentic RAG studies. Plain RAG and the agent get the same answer prompt and the same number of passages.
2. **PairRepair**, a small repair step for the evidence of any RAG system. It follows title mentions and changes at most one passage. It needs no language model call and no training.

## Main results

EM is exact match in percent. Differences are in points, with 95% intervals over questions. The reader is qwen2.5:7b unless noted.

### How much of an agent's gain is retrieval?

| Study | As published | Controlled comparison | Gain that remains |
|---|---|---|---|
| First study ([arXiv 2606.21553](https://arxiv.org/abs/2606.21553)), HotpotQA, 1,500 questions | +13.1 [10.6, 15.6] | same answer prompt | **−0.7 [−2.7, 1.2]**, no gain shown |
| Second study ([Agentic-RAG](https://github.com/VishalSaravanan02/Agentic-RAG)), HotpotQA, 1,000 questions | +7.6 [5.5, 9.8] against 5 passages | same number of passages | **+4.7 [2.6, 6.9]**, a real gain |

In the first study the gain comes from the prompt (+13.8 [11.5, 16.1]). A hand check of 100 answers did not show that this prompt gives more correct answers. Agents can help, as the second study shows. The size of the help depends on what is held equal.

### What does PairRepair add?

| Questions | Starting evidence | EM before | EM after | Change |
|---|---|---|---|---|
| HotpotQA, 1,500 | plain RAG, first study | 57.5 | 62.1 | +4.6 [3.4, 5.9] |
| HotpotQA, 1,500 | best agent, first study | 56.8 | 62.3 | +5.5 [4.3, 6.8] |
| HotpotQA, 1,000 | plain RAG, second study | 33.2 | 44.8 | +11.6 [9.4, 13.8] |
| HotpotQA, 1,000 | full agent, second study | 37.9 | 46.0 | +8.1 [6.2, 10.1] |
| HotpotQA, 1,000 | BM25 over 5,233,329 Wikipedia introductions | 44.4 | 52.6 | +8.2 [6.3, 10.1] |
| 2WikiMultiHopQA, 987 | hybrid search | 28.2 | 34.8 | +6.6 [4.9, 8.4] |
| MuSiQue, 1,000 | hybrid search | 16.4 | 18.0 | +1.6 [0.4, 2.8], below our bar of +2.0 |

![Change in exact match through PairRepair](assets/gains.png)

### Limits

- PairRepair **fails on MuSiQue**. Title mentions reach all missing passages for only 34% of its incomplete questions, against 97% on 2WikiMultiHopQA.
- The idea of following title mentions is not new. [TitleBridge](https://arxiv.org/abs/2612.45681) and [Title Anchors](https://arxiv.org/abs/2612.36692) use it too. Which method finds more evidence depends on the collection, and both find more than PairRepair on 2WikiMultiHopQA.
- With llama3.1:8b the gains are smaller, and on one of the two 2WikiMultiHopQA sets no gain is shown.
- HotpotQA was written from linked Wikipedia introductions, which favors title links. Both readers are small models.

## How PairRepair works

![PairRepair](assets/method.png)

1. **Candidates.** Take all passages linked to a held passage: one text names the title of the other.
2. **Pair score.** Score each candidate together with its partner, by the share of question words that the two cover, weighted by rarity.
3. **Gap check.** Go on only if this pair scores higher than the best linked pair already held.
4. **Exchange.** Add the candidate. If the list is full, the last passage that is not the partner leaves.

To use it on your own passages, run this from the `scripts` folder:

```python
import pair_repair as P

passages = [("Impacto", "Impacto is a single by Daddy Yankee."),
            ("Daddy Yankee", "Daddy Yankee is the stage name of Ramon Ayala."),
            ("Dua Lipa", "Dua Lipa is an English singer.")]
C = P.Corpus(passages)                       # link index, built once
question = "What is the real name of the performer who released the single Impacto?"
S = [0, 2]                                   # passages your search returned, best first
for j, partner in P.pick("gap", C, question, S):
    S, _ = P.change(S, j, partner)
print([C.title[i] for i in S])               # ['Impacto', 'Dua Lipa', 'Daddy Yankee']
```

## Repository

```
scripts/
  reproduce_all.py              one command for every reported result
  reproduce_ablation_paper.py   first study: reproduction, exchange of evidence and prompt
  nine_agents.py                first study: all nine agent configurations
  hand_check.py                 first study: blind hand check of 100 answers
  equal_passages.py             second study: same number of passages
  pair_repair.py                PairRepair, and its tests on the first study
  pair_repair_wide.py           2WikiMultiHopQA and MuSiQue
  pair_repair_wiki.py           all Wikipedia introductions: index and evidence
  wiki_answers.py               all Wikipedia introductions: answers
  title_bridge.py               comparison with TitleBridge
  title_anchor_compare.py       comparison with Title Anchors, 2WikiMultiHopQA and MuSiQue
  title_anchor_agents.py        comparison with Title Anchors, second study
  find_names.py                 entity names for Title Anchors (spaCy)
  answer_order.py, repair_set.py, chain_reader.py    output order and the ideas that were dropped
  deeper_analysis.py            question types, evidence states, search ranks, remaining errors, cost
  audit_logs.py                 checks the saved answers
reports/                        *_RULES.md: rules fixed before a test; the others: results
  RUN_HISTORY.md                every run, failed and withdrawn ones included
results/tables/                 52,321 saved model answers and the saved search results
tests/                          unit tests, no model or download needed
```

## Setup

Windows PowerShell, Python 3.11:

```powershell
git clone https://github.com/Adithyaa-Kumar/agenticRAG.git
cd agenticRAG
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m spacy download en_core_web_sm
python -m pytest
```

On Linux or macOS, activate with `source .venv/bin/activate` and write paths with `/`.

## Reproduce the results

```powershell
ollama pull nomic-embed-text
ollama pull all-minilm
python scripts\reproduce_all.py
```

This rebuilds every table from the saved answers and compares 289 numbers and verdicts with the reported ones. No reader model is called. On our laptop all 289 matched on 1 January 2027.

The first run needs more than the later ones:

- **Ollama** computes passage embeddings with the two small models above.
- **Downloads** go to `data/raw`. Source files are checked against a fixed hash where one is set.
- **Disk:** about 15 GB must be free, because the Wikipedia part (643 MB to download) builds a search index.

Single parts run on their own, for example:

```powershell
python scripts\pair_repair.py --check                     # evidence of all ten systems of the first study
python scripts\pair_repair.py --saved                     # answers, from the saved log
python scripts\equal_passages.py --saved                  # second study
python scripts\deeper_analysis.py                         # needs the files of the steps above
```

To ask the reader again, run `ollama pull qwen2.5:7b` and `ollama pull llama3.1:8b`, then `python scripts\reproduce_all.py --fresh`. It repeats the first study, the PairRepair answers and the wider test, takes about 30 hours on a laptop with an RTX 3050, and writes to `results/fresh_run`.

## How the tests were run

- The question, data, measure and decision rule of each confirmatory test were written down before the run, in `reports/*_RULES.md` and `reports/PHASE4_PROPOSAL.md`. Later changes are marked there.
- PairRepair was fixed on 27 December 2026 and not changed afterwards.
- A gain counts only if it is at least 2.0 EM points and its 95% interval lies above 0 (10,000 bootstrap samples of the questions).
- `reports/DEEPER_ANALYSIS.md` was made after the results were known. It describes them and proves nothing by itself.

The project began with another topic, fault diagnosis in RAG. That part was stopped and is not in the paper. Its runs are listed in `reports/RUN_HISTORY.md`, and its code is in the git history at commit `0506cc6`.

## Data and sources

The scripts download the data from their authors; it is not copied here.

| Source | Used for |
|---|---|
| [agentic-rag-eval](https://github.com/sherozshaikh/agentic-rag-eval) (S. Shaikh, arXiv 2606.21553) | released prompts, passages and answers of the first study |
| [Agentic-RAG](https://github.com/VishalSaravanan02/Agentic-RAG) (V. Saravanan) | released logs and answer prompt of the second study |
| [HotpotQA](https://hotpotqa.github.io) and its [BEIR](https://github.com/beir-cellar/beir) version | questions and Wikipedia introductions |
| [HippoRAG](https://github.com/OSU-NLP-Group/HippoRAG) | the 2WikiMultiHopQA and MuSiQue sets of 1,000 questions |

TitleBridge and Title Anchors were written again from their papers. No code of their authors is included.

## Use of AI

Claude (Anthropic) was used to write the code and tests, and to search the literature. The authors planned the research, ran the experiments, analyze the result and improve, and are responsible for the content.

## Citation

```bibtex
@misc{pairrepair2027,
  title  = {PairRepair: Title-Link Evidence Repair and Controlled Re-Evaluation of Plain and Agentic Multi-Hop RAG},
  author = {Adithyaa K and Harshita K},
  year   = {2027},
  note   = {Manuscript in preparation},
  url    = {https://github.com/Adithyaa-Kumar/agenticRAG}
}
```
