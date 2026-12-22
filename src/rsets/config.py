"""Project paths and model-alias resolution (configs/models.yaml is the single source of model tags)."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

import yaml

ROOT = Path(__file__).resolve().parents[2]
MODELS_YAML = ROOT / "configs" / "models.yaml"


def load_models(path: Optional[Path] = None) -> dict:
    with Path(path or MODELS_YAML).open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def resolve_model(name: str, path: Optional[Path] = None) -> str:
    """'primary' / 'dev' / ... -> Ollama tag from models.yaml; anything else is treated as a literal tag."""
    return load_models(path).get("models", {}).get(name, name)


def model_slug(tag: str) -> str:
    """Filesystem-safe model id used to tag every output file, e.g. qwen2.5:7b -> qwen2.5_7b."""
    return re.sub(r"[^A-Za-z0-9._-]", "_", tag)


def scale_bench(bench: dict, scale: str) -> dict:
    """bench.yaml with the scale's overrides applied (keys: tiers, gold_min_count). Unspecified keys keep the global value, so the pilot is unchanged."""
    sc = bench["scales"][scale]
    out = dict(bench, tiers=sc.get("tiers", bench["tiers"]))
    if "gold_min_count" in sc:
        out["entity"] = dict(bench["entity"], gold_min_count=sc["gold_min_count"])
    return out
