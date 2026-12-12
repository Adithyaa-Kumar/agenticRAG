#!/usr/bin/env python3
"""Resource bootstrap for the repair-set attribution project.

Subcommands
-----------
  check      environment audit (python, GPU/VRAM, disk, packages, HF reachability)
  list       print every planned resource with size and role (offline)
  download   fetch resources; resumable, per-item error isolation, marker files
  verify     load/inspect every resource, write manifests/resources_manifest.json

Design rules: one RESOURCES table is the single source of truth; every download
is wrapped so one failure never aborts the rest; nothing is guessed about remote
file names (GGUF files are chosen by pattern from the repo listing).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import shutil
import subprocess
import sys
import time
import urllib.request
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]
MANIFESTS = ROOT / "manifests"
IGNORE_WEIGHTS = ["*.onnx", "onnx/*", "openvino/*", "*.h5", "*.msgpack", "*.ot",
                  "tf_model*", "flax_model*", "*.tflite", "*.mlmodel", "coreml/*"]


@dataclass(frozen=True)
class Res:
    key: str
    kind: str          # gguf | hf_model | hf_dataset | hf_load | git
    src: str           # HF repo id or git URL
    dest: str          # path relative to ROOT
    group: str         # datasets | models | embeds | repos
    gb: float          # approximate download size
    role: str
    opt: str = ""      # gguf: quant substring; hf_load: "config|split"
    required: bool = True


RESOURCES: list[Res] = [
    # ---- datasets ---------------------------------------------------------
    Res("multihoprag", "hf_dataset", "yixuantt/MultiHopRAG", "data/raw/multihoprag", "datasets", 0.1,
        "PRIMARY: news corpus + 2556 multi-hop queries (ODC-BY)"),
    Res("musique_val", "hf_load", "dgslibisey/MuSiQue", "data/raw/musique_validation.jsonl", "datasets", 0.1,
        "REPLICATION: 2-4 hop questions; comparable to AgenticRAG-FP", opt="|validation", required=False),
    Res("hotpot_val", "hf_load", "hotpotqa/hotpot_qa", "data/raw/hotpotqa_distractor_validation.jsonl", "datasets", 0.2,
        "REPLICATION (optional): 2-hop questions", opt="distractor|validation", required=False),
    Res("agenticrag_fp", "hf_dataset", "anote-ai/AgenticRag", "data/raw/agenticrag_fp", "datasets", 0.1,
        "REFERENCE: released benchmark of the closest prior work", required=False),
    # ---- generator / judge models (GGUF, llama.cpp) -----------------------
    Res("qwen7b", "gguf", "bartowski/Qwen2.5-7B-Instruct-GGUF", "models/gguf/qwen2.5-7b-instruct-q4_k_m.gguf",
        "models", 4.7, "PRIMARY specialists + arbiter", opt="q4_k_m"),
    Res("llama8b", "gguf", "bartowski/Meta-Llama-3.1-8B-Instruct-GGUF", "models/gguf/llama-3.1-8b-instruct-q4_k_m.gguf",
        "models", 4.9, "REPLICATION backbone + cross-family judge (partial GPU offload)", opt="q4_k_m"),
    Res("qwen3b", "gguf", "bartowski/Qwen2.5-3B-Instruct-GGUF", "models/gguf/qwen2.5-3b-instruct-q4_k_m.gguf",
        "models", 1.9, "DEV: fast iteration and unit tests", opt="q4_k_m"),
    Res("llama3b", "gguf", "bartowski/Llama-3.2-3B-Instruct-GGUF", "models/gguf/llama-3.2-3b-instruct-q4_k_m.gguf",
        "models", 2.0, "DEV: cross-family judge during development", opt="q4_k_m"),
    # ---- embedding / NLI (dependence clustering, retrieval) ---------------
    Res("bge_small", "hf_model", "BAAI/bge-small-en-v1.5", "models/hf/bge-small-en-v1.5", "embeds", 0.13,
        "dense retrieval + cluster induction"),
    Res("minilm", "hf_model", "sentence-transformers/all-MiniLM-L6-v2", "models/hf/all-MiniLM-L6-v2", "embeds", 0.09,
        "dense retriever used by AgenticRAG-FP (comparability)"),
    Res("nli_deberta", "hf_model", "cross-encoder/nli-deberta-v3-base", "models/hf/nli-deberta-v3-base", "embeds", 0.74,
        "claim entailment for dependence-cluster induction (RQ4)"),
    # ---- reference code (read-only) ---------------------------------------
    Res("ref_multihoprag", "git", "https://github.com/yixuantt/MultiHop-RAG", "refs/MultiHop-RAG", "repos", 0.01,
        "dataset authors' retrieval/QA scripts; read for schema and eval conventions"),
    Res("ref_agenticrag_fp", "git", "https://github.com/anote-ai/Research-AgenticRAG", "refs/Research-AgenticRAG", "repos", 0.01,
        "closest prior work; NO LICENSE FILE -> read only, reimplement independently, cite"),
    Res("ref_edge", "git", "https://github.com/JuneHou/EDGE", "refs/EDGE", "repos", 0.01,
        "multi-error attribution baseline family; read only", required=False),
]
BY_KEY = {r.key: r for r in RESOURCES}


# --------------------------------------------------------------------------- helpers
def marker(r: Res) -> Path:
    d = ROOT / r.dest
    return d.parent / f".{d.name}.complete"


def is_done(r: Res) -> bool:
    return marker(r).exists() and (ROOT / r.dest).exists()


def hf_revision(r: Res) -> str:
    try:
        from huggingface_hub import HfApi
        api = HfApi()
        if r.kind == "hf_dataset" or r.kind == "hf_load":
            return api.dataset_info(r.src).sha or ""
        return api.model_info(r.src).sha or ""
    except Exception:
        return ""


def sha256(p: Path, chunk: int = 1 << 23) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def tree_files(p: Path) -> list[Path]:
    if p.is_file():
        return [p]
    return sorted(x for x in p.rglob("*") if x.is_file() and ".git" not in x.parts)


def pick_gguf(files: list[str], quant: str) -> Optional[str]:
    cand = [f for f in files if f.lower().endswith(".gguf") and quant.lower() in f.lower()
            and "-of-" not in f.lower() and "imatrix" not in f.lower()]
    return sorted(cand, key=len)[0] if cand else None


# --------------------------------------------------------------------------- download
def dl_gguf(r: Res) -> dict:
    from huggingface_hub import HfApi, hf_hub_download
    files = HfApi().list_repo_files(r.src)
    name = pick_gguf(files, r.opt)
    if not name:
        raise RuntimeError(f"no '{r.opt}' single-file GGUF in {r.src}; files: {files[:15]}")
    dest = ROOT / r.dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmpdir = dest.parent / f"_dl_{r.key}"
    try:
        got = Path(hf_hub_download(r.src, name, local_dir=str(tmpdir)))
        if dest.exists():
            dest.unlink()
        shutil.move(str(got), str(dest))
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
    return {"hf_file": name}


def dl_snapshot(r: Res, repo_type: str) -> dict:
    from huggingface_hub import HfApi, snapshot_download
    ign: list[str] = []
    if repo_type == "model":
        files = HfApi().list_repo_files(r.src)
        ign = list(IGNORE_WEIGHTS)
        if any(f.endswith(".safetensors") for f in files):
            ign += ["*.bin", "*.pt", "*.pth"]
    dest = ROOT / r.dest
    dest.mkdir(parents=True, exist_ok=True)
    snapshot_download(r.src, repo_type=repo_type, local_dir=str(dest), ignore_patterns=ign or None)
    shutil.rmtree(dest / ".cache", ignore_errors=True)
    return {}


def dl_hf_load(r: Res) -> dict:
    from datasets import load_dataset
    cfg, split = r.opt.split("|")
    cfg = cfg or None
    try:
        ds = load_dataset(r.src, cfg, split=split)
    except Exception as e1:  # script-based datasets: fall back to the auto-converted parquet branch
        try:
            ds = load_dataset(r.src, cfg, split=split, revision="refs/convert/parquet")
        except Exception as e2:
            raise RuntimeError(f"load_dataset failed: {e1!r} | parquet fallback: {e2!r}")
    dest = ROOT / r.dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    ds.to_json(str(dest), lines=True)
    return {"rows": len(ds), "columns": list(ds.column_names)}


def dl_git(r: Res, force: bool) -> dict:
    dest = ROOT / r.dest
    if dest.exists() and force:
        shutil.rmtree(dest, ignore_errors=True)
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "--depth", "1", r.src, str(dest)], check=True, timeout=600)
    sha = subprocess.run(["git", "-C", str(dest), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    return {"commit": sha}


def download_one(r: Res, force: bool) -> dict:
    if r.kind == "gguf":
        info = dl_gguf(r)
    elif r.kind == "hf_model":
        info = dl_snapshot(r, "model")
    elif r.kind == "hf_dataset":
        info = dl_snapshot(r, "dataset")
    elif r.kind == "hf_load":
        info = dl_hf_load(r)
    elif r.kind == "git":
        info = dl_git(r, force)
    else:
        raise ValueError(r.kind)
    if r.kind != "git":
        info["revision"] = hf_revision(r)
    info["downloaded_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    marker(r).write_text(json.dumps(info, indent=2))
    return info


def cmd_download(a: argparse.Namespace) -> int:
    sel = [r for r in RESOURCES
           if (not a.only or r.group in a.only) and (not a.key or r.key in a.key)
           and (a.optional or r.required or a.key)]
    total = sum(r.gb for r in sel)
    print(f"plan: {len(sel)} resources, ~{total:.1f} GB")
    for r in sel:
        state = "done" if is_done(r) else "todo"
        print(f"  [{state}] {r.key:<18} {r.group:<9} ~{r.gb:>4.1f} GB  {r.src}")
    if a.dry_run:
        return 0
    fails: list[tuple[str, str]] = []
    for r in sel:
        if is_done(r) and not a.force:
            continue
        print(f"-> {r.key} ...", flush=True)
        try:
            info = download_one(r, a.force)
            print(f"   ok {info}")
        except Exception as e:
            fails.append((r.key, repr(e)[:300]))
            print(f"   FAILED: {repr(e)[:300]}")
    print("\nsummary:", "all requested resources downloaded" if not fails else f"{len(fails)} failed")
    for k, e in fails:
        tag = "REQUIRED" if BY_KEY[k].required else "optional"
        print(f"  - {k} ({tag}): {e}")
    return 1 if any(BY_KEY[k].required for k, _ in fails) else 0


# --------------------------------------------------------------------------- verify
def _jload(p: Path):
    with p.open("r", encoding="utf-8") as f:
        return json.load(f)


def verify_multihoprag(root: Path) -> dict:
    js = {p.name.lower(): p for p in root.rglob("*.json")}
    qp = next((p for n, p in js.items() if n.startswith("multihoprag")), None)
    cp = next((p for n, p in js.items() if n.startswith("corpus")), None)
    if not qp or not cp:
        return {"ok": False, "why": f"queries/corpus json not found; json files: {sorted(js)[:10]}"}
    q, c = _jload(qp), _jload(cp)
    out = {"ok": True, "queries": len(q), "corpus_docs": len(c), "query_keys": sorted(q[0].keys()),
           "corpus_keys": sorted(c[0].keys()), "question_types": dict(Counter(x.get("question_type") for x in q)),
           "queries_file": qp.name, "corpus_file": cp.name}
    ev = q[0].get("evidence_list") or []
    out["evidence_keys"] = sorted(ev[0].keys()) if ev else []
    out["warn"] = [] if len(q) == 2556 else [f"expected 2556 queries per README, found {len(q)}"]
    return out


def verify_one(r: Res) -> dict:
    p = ROOT / r.dest
    if not p.exists():
        return {"ok": False, "why": "missing"}
    if r.kind == "gguf":
        with p.open("rb") as f:
            magic = f.read(4)
        size = p.stat().st_size
        return {"ok": magic == b"GGUF" and size > 5e8, "size_gb": round(size / 1e9, 2), "magic": magic.decode("latin1")}
    if r.kind == "hf_model":
        has = any((p / n).exists() for n in ("config.json", "modules.json"))
        w = [x.name for x in p.glob("*") if x.suffix in (".safetensors", ".bin")]
        return {"ok": has and bool(w), "weights": w}
    if r.kind == "hf_dataset":
        if r.key == "multihoprag":
            return verify_multihoprag(p)
        n = len(tree_files(p))
        return {"ok": n > 0, "files": n}
    if r.kind == "hf_load":
        with p.open("r", encoding="utf-8") as f:
            first = json.loads(f.readline() or "{}")
            n = 1 + sum(1 for _ in f)
        return {"ok": n > 100 and bool(first), "rows": n, "keys": sorted(first.keys())}
    if r.kind == "git":
        sha = subprocess.run(["git", "-C", str(p), "rev-parse", "HEAD"], capture_output=True, text=True)
        lic = [x.name for x in p.glob("*") if x.name.lower().startswith(("license", "licence", "copying"))]
        return {"ok": sha.returncode == 0, "commit": sha.stdout.strip(), "license_files": lic}
    return {"ok": False, "why": "unknown kind"}


def load_old_hashes(manifest_path: Path) -> dict:
    """path -> (bytes, sha256) from a previous manifest; empty if missing or unreadable."""
    try:
        data = json.loads(manifest_path.read_text())
        return {f["path"]: (f["bytes"], f["sha256"]) for r in data["resources"].values() for f in r.get("files", [])}
    except Exception:
        return {}


def file_entry(fp: Path, old: dict, no_hash: bool) -> dict:
    rel = str(fp.relative_to(ROOT)).replace("\\", "/")
    size = fp.stat().st_size
    if no_hash:  # reuse the recorded checksum only if the file size is unchanged
        sha = old[rel][1] if rel in old and old[rel][0] == size else ""
    else:
        sha = sha256(fp)
    return {"path": rel, "bytes": size, "sha256": sha}


def cmd_verify(a: argparse.Namespace) -> int:
    MANIFESTS.mkdir(exist_ok=True)
    old_hashes = load_old_hashes(MANIFESTS / "resources_manifest.json")
    manifest = {"created": time.strftime("%Y-%m-%dT%H:%M:%S"), "python": sys.version.split()[0],
                "platform": platform.platform(), "resources": {}}
    bad_required = 0
    for r in RESOURCES:
        res = verify_one(r)
        meta = {}
        if marker(r).exists():
            try:
                meta = json.loads(marker(r).read_text())
            except Exception:
                meta = {}
        files = []
        if res.get("ok"):
            files = [file_entry(fp, old_hashes, a.no_hash) for fp in tree_files(ROOT / r.dest)]
        manifest["resources"][r.key] = {"src": r.src, "kind": r.kind, "required": r.required, "verify": res,
                                        "download_meta": meta, "files": files}
        status = "OK " if res.get("ok") else ("MISSING" if res.get("why") == "missing" else "BAD")
        tag = "" if r.required else " (optional)"
        print(f"[{status:<7}] {r.key:<18}{tag} {json.dumps({k: v for k, v in res.items() if k != 'ok'})[:200]}")
        if not res.get("ok") and r.required:
            bad_required += 1
    out = MANIFESTS / "resources_manifest.json"
    out.write_text(json.dumps(manifest, indent=2))
    print(f"\nmanifest -> {out.relative_to(ROOT)}")
    print("RESOURCE GATE:", "PASS" if bad_required == 0 else f"FAIL ({bad_required} required resources not OK)")
    return 0 if bad_required == 0 else 1


# --------------------------------------------------------------------------- list / check
def cmd_list(_: argparse.Namespace) -> int:
    for g in ("datasets", "models", "embeds", "repos"):
        rows = [r for r in RESOURCES if r.group == g]
        print(f"\n[{g}]  ~{sum(r.gb for r in rows):.1f} GB")
        for r in rows:
            print(f"  {r.key:<18} {'req' if r.required else 'opt'}  ~{r.gb:>4.1f} GB  {r.role}")
    print(f"\ntotal ~{sum(r.gb for r in RESOURCES):.1f} GB")
    return 0


def _mod(name: str) -> tuple[bool, str]:
    try:
        m = __import__(name)
        return True, getattr(m, "__version__", "?")
    except Exception as e:
        return False, type(e).__name__


def cmd_check(_: argparse.Namespace) -> int:
    hard = 0
    py = sys.version_info
    ok = (3, 10) <= (py.major, py.minor) <= (3, 12)
    print(f"python        {py.major}.{py.minor}.{py.micro}  {'OK' if ok else 'WARN: use 3.10-3.12 for wheel availability'}")
    print(f"platform      {platform.platform()}")
    free = shutil.disk_usage(ROOT).free / 1e9
    need = sum(r.gb for r in RESOURCES) * 1.5 + 10
    print(f"disk free     {free:.0f} GB (need ~{need:.0f})  {'OK' if free >= need else 'FAIL'}")
    hard += free < need
    try:
        o = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,memory.free,driver_version",
                            "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=15)
        print(f"nvidia-smi    {o.stdout.strip() or o.stderr.strip()}  (name, total MiB, free MiB, driver)")
    except Exception as e:
        print(f"nvidia-smi    not available ({type(e).__name__})")
    for name in ("torch", "huggingface_hub", "datasets", "transformers", "sentence_transformers", "rank_bm25",
                 "spacy", "sklearn", "scipy", "statsmodels", "pandas", "numpy", "yaml", "tqdm", "llama_cpp"):
        good, ver = _mod(name)
        print(f"{name:<13} {'OK ' + ver if good else 'MISSING (' + ver + ')'}")
    try:
        import torch
        print(f"torch.cuda    available={torch.cuda.is_available()} cuda={torch.version.cuda}"
              + (f" device={torch.cuda.get_device_name(0)} vram={torch.cuda.get_device_properties(0).total_memory/2**30:.1f} GiB"
                 if torch.cuda.is_available() else ""))
    except Exception:
        pass
    try:
        import spacy
        spacy.load("en_core_web_sm")
        print("spacy model   OK en_core_web_sm")
    except Exception:
        print("spacy model   MISSING -> python -m spacy download en_core_web_sm")
    if shutil.which("ollama"):
        print("ollama        found")
        try:
            o = subprocess.run(["ollama", "list"], capture_output=True, text=True, timeout=15)
            for line in (o.stdout or o.stderr).strip().splitlines():
                print(f"              {line}")
        except Exception as e:
            print(f"              (ollama list failed: {type(e).__name__})")
    else:
        print("ollama        NOT FOUND -> install from https://ollama.com/download (primary LLM backend)")
    print(f"git           {'found' if shutil.which('git') else 'MISSING (needed for reference repos)'}")
    try:
        urllib.request.urlopen(urllib.request.Request("https://huggingface.co", method="HEAD"), timeout=8)
        print("huggingface   reachable")
    except Exception as e:
        print(f"huggingface   NOT reachable ({type(e).__name__}) -> downloads will fail")
    print("\nCHECK:", "PASS" if hard == 0 else "FAIL (hard requirement unmet)")
    return 0 if hard == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check").set_defaults(fn=cmd_check)
    sub.add_parser("list").set_defaults(fn=cmd_list)
    d = sub.add_parser("download")
    d.add_argument("--only", nargs="*", choices=["datasets", "models", "embeds", "repos"])
    d.add_argument("--key", nargs="*", choices=sorted(BY_KEY))
    d.add_argument("--optional", action="store_true", help="also fetch optional resources")
    d.add_argument("--force", action="store_true")
    d.add_argument("--dry-run", action="store_true")
    d.set_defaults(fn=cmd_download)
    v = sub.add_parser("verify")
    v.add_argument("--no-hash", action="store_true", help="skip sha256 (faster)")
    v.set_defaults(fn=cmd_verify)
    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
