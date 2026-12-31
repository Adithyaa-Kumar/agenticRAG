#!/usr/bin/env python3
"""Named entities of a list of texts, spaCy en_core_web_sm. Called by title_anchor_agents.py with the Python of its own environment, so spaCy never touches the main one.
python find_names.py in.json out.json      in: list of texts, out: per text a list of [name, type]"""
import json
import os
import sys
import time

import spacy

nlp = spacy.load("en_core_web_sm")
with open(sys.argv[1], encoding="utf-8") as f:
    texts = json.load(f)
print(f"spaCy {spacy.__version__}, model {nlp.meta['version']}, {len(texts)} texts, processor only", flush=True)
out, t0 = [], time.perf_counter()
for d in nlp.pipe(texts, batch_size=64):
    out.append([[x.text, x.label_] for x in d.ents])
    if len(out) % 5000 == 0:
        print(f"  {len(out)}/{len(texts)}   about {(time.perf_counter() - t0) / len(out) * (len(texts) - len(out)) / 60:.0f} min left", flush=True)
        time.sleep(5)                                                     # against heat
with open(sys.argv[2] + ".part", "w", encoding="utf-8") as f:
    json.dump(out, f)
os.replace(sys.argv[2] + ".part", sys.argv[2])
