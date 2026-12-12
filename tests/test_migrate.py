"""Migration safety tests on a throw-away agenticRAG-like tree."""
import importlib.util
import sys
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location("mig", Path(__file__).resolve().parents[1] / "scripts" / "migrate_from_repairsets.py")
mig = importlib.util.module_from_spec(SPEC); sys.modules["mig"] = mig; SPEC.loader.exec_module(mig)


def w(p: Path, text="x", binary=False):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text if binary else text.encode())
    return p


@pytest.fixture()
def tree(tmp_path):
    parent = tmp_path / "agenticRAG"
    src, dst = parent / "repairsets", parent / "rag"
    w(dst / "scripts" / "setup_resources.py", "NEW")
    w(dst / "README.md", "same")
    # old folder
    w(src / "data/raw/multihoprag/MultiHopRAG.json", "[]")
    w(src / "data/raw/.multihoprag.complete", "{}")
    w(src / "models/gguf/m.gguf", b"GGUF" * 10, binary=True)
    w(src / "models/gguf/.m.gguf.complete", "{}")
    w(src / "refs/R/.git/objects/ab", "obj")
    w(src / "manifests/resources_manifest.json", '{"resources": {}}')
    w(src / "README.md", "same")                       # identical to dst -> dropped
    w(src / "scripts/setup_resources.py", "OLD")        # differs from dst -> preserved
    w(src / "scripts/my_notes.py", "mine")              # user-created -> preserved
    w(src / "__pycache__/a.pyc", "junk")
    w(src / ".git/HEAD", "ref")
    w(src / "r2_patch.zip", "zip")
    w(parent / "repairsets_resource_kit.zip", "zip")
    return parent, src, dst


def test_dry_run_changes_nothing(tree):
    parent, src, dst = tree
    assert mig.run(src, dst, dry_run=True, out=lambda *_: None) == 0
    assert (src / "models/gguf/m.gguf").exists() and not (dst / "models/gguf/m.gguf").exists()


def test_full_migration(tree):
    parent, src, dst = tree
    assert mig.run(src, dst, assume_yes=True, out=lambda *_: None) == 0
    assert not src.exists()
    for rel in ("data/raw/multihoprag/MultiHopRAG.json", "data/raw/.multihoprag.complete", "models/gguf/m.gguf",
                "models/gguf/.m.gguf.complete", "refs/R/.git/objects/ab", "manifests/resources_manifest.json"):
        assert (dst / rel).exists(), rel
    assert (dst / "_legacy_extras/scripts/setup_resources.py").read_text() == "OLD"
    assert (dst / "_legacy_extras/scripts/my_notes.py").read_text() == "mine"
    assert not (dst / "_legacy_extras/README.md").exists()
    assert (dst / "scripts/setup_resources.py").read_text() == "NEW"      # new code untouched
    assert not (parent / "repairsets_resource_kit.zip").exists()
    assert not (dst / ".git").exists()


def test_keep_git(tree):
    parent, src, dst = tree
    assert mig.run(src, dst, assume_yes=True, keep_git=True, out=lambda *_: None) == 0
    assert (dst / ".git/HEAD").exists()


def test_conflict_blocks_deletion(tree):
    parent, src, dst = tree
    w(dst / "data/raw/multihoprag/MultiHopRAG.json", "DIFFERENT")
    assert mig.run(src, dst, assume_yes=True, out=lambda *_: None) == 1
    assert (src / "data/raw/multihoprag/MultiHopRAG.json").read_text() == "[]"   # nothing lost
    assert (src / "models/gguf/m.gguf").exists() or (dst / "models/gguf/m.gguf").exists()


def test_idempotent_and_guards(tree, tmp_path):
    parent, src, dst = tree
    assert mig.run(parent / "nope", dst, assume_yes=True, out=lambda *_: None) == 0
    assert mig.run(src, tmp_path, assume_yes=True, out=lambda *_: None) == 2      # dst is not the rag project


def test_refuses_when_cwd_inside_source(tree, monkeypatch):
    parent, src, dst = tree
    monkeypatch.chdir(src)
    assert mig.run(src, dst, assume_yes=True, out=lambda *_: None) == 2
