"""Offline tests for the pure logic in scripts/setup_resources.py (no network)."""
import importlib.util, json, sys
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("sr", Path(__file__).resolve().parents[1] / "scripts" / "setup_resources.py")
sr = importlib.util.module_from_spec(SPEC); sys.modules["sr"] = sr; SPEC.loader.exec_module(sr)


def test_pick_gguf_prefers_plain_q4km_and_skips_shards():
    files = ["README.md", "M-Q4_K_L.gguf", "M-Q4_K_M.gguf", "M-Q4_K_M-imatrix.gguf",
             "M-Q4_K_M-00001-of-00002.gguf", "M-Q8_0.gguf"]
    assert sr.pick_gguf(files, "q4_k_m") == "M-Q4_K_M.gguf"
    assert sr.pick_gguf(["a.txt"], "q4_k_m") is None


def test_verify_multihoprag_schema(tmp_path):
    q = [{"query": "q", "answer": "a", "question_type": "inference_query",
          "evidence_list": [{"title": "t", "source": "s", "fact": "f"}]}] * 3
    c = [{"title": "t", "body": "b", "source": "s"}]
    (tmp_path / "MultiHopRAG.json").write_text(json.dumps(q))
    (tmp_path / "corpus.json").write_text(json.dumps(c))
    out = sr.verify_multihoprag(tmp_path)
    assert out["ok"] and out["queries"] == 3 and out["corpus_docs"] == 1
    assert out["evidence_keys"] == ["fact", "source", "title"] and out["warn"]
    assert not sr.verify_multihoprag(tmp_path / "nowhere")["ok"]


def test_verify_gguf_and_jsonl(monkeypatch, tmp_path):
    monkeypatch.setattr(sr, "ROOT", tmp_path)
    g = sr.Res("g", "gguf", "x/y", "m/g.gguf", "models", 1, "t", opt="q4_k_m")
    (tmp_path / "m").mkdir(); (tmp_path / "m/g.gguf").write_bytes(b"GGUF" + b"\0" * 10)
    assert sr.verify_one(g)["ok"] is False          # too small to be a real model
    assert sr.verify_one(g)["magic"] == "GGUF"
    j = sr.Res("j", "hf_load", "x/y", "m/j.jsonl", "datasets", 1, "t", opt="|validation")
    (tmp_path / "m/j.jsonl").write_text("\n".join(json.dumps({"id": i, "q": "x"}) for i in range(200)))
    r = sr.verify_one(j)
    assert r["ok"] and r["rows"] == 200 and r["keys"] == ["id", "q"]


def test_marker_and_done(monkeypatch, tmp_path):
    monkeypatch.setattr(sr, "ROOT", tmp_path)
    r = sr.Res("d", "hf_dataset", "x/y", "data/raw/d", "datasets", 1, "t")
    assert not sr.is_done(r)
    (tmp_path / "data/raw/d").mkdir(parents=True); sr.marker(r).write_text("{}")
    assert sr.is_done(r)


def test_resource_table_integrity():
    assert len({r.key for r in sr.RESOURCES}) == len(sr.RESOURCES)
    assert all(r.kind in {"gguf", "hf_model", "hf_dataset", "hf_load", "git"} for r in sr.RESOURCES)
    assert all(r.kind != "hf_load" or r.opt.count("|") == 1 for r in sr.RESOURCES)


def test_hash_reuse_on_no_hash(monkeypatch, tmp_path):
    monkeypatch.setattr(sr, "ROOT", tmp_path)
    f = tmp_path / "models" / "a.bin"
    f.parent.mkdir(); f.write_bytes(b"12345")
    old = {"models/a.bin": (5, "abc")}
    assert sr.file_entry(f, old, True)["sha256"] == "abc"                  # reused
    assert sr.file_entry(f, {"models/a.bin": (9, "abc")}, True)["sha256"] == ""   # size changed -> not trusted
    assert sr.file_entry(f, {}, False)["sha256"] == sr.sha256(f)           # real hash on demand
