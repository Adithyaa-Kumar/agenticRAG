"""Deterministic, disk-cached LLM access. Every model call in the project goes through this module.

OllamaLLM   : thin HTTP client for a local Ollama server (greedy decoding, fixed seed).
CachedLLM   : wraps any LLM; identical (model, messages, options) never run twice, and the cache
              survives restarts. Repair-set enumeration relies on this to stay cheap and resumable.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.request
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Optional

DEFAULT_OPTIONS = {"temperature": 0.0, "top_k": 1, "seed": 0, "num_ctx": 4096}


@dataclass(frozen=True)
class Gen:
    text: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    seconds: float = 0.0        # wall clock of the call
    gen_seconds: float = 0.0    # pure decoding time reported by the server
    server_seconds: float = 0.0  # total time the server spent on the request (load + prompt + decode)
    prompt_eval_seconds: float = 0.0
    cached: bool = False

    @property
    def gen_tps(self) -> float:
        return self.completion_tokens / self.gen_seconds if self.gen_seconds > 0 else 0.0


class OllamaLLM:
    def __init__(self, model: str, host: str = "http://127.0.0.1:11434", options: Optional[dict] = None,
                 timeout: float = 600.0, keep_alive: str = "30m"):
        self.model = model
        self.host = host.rstrip("/")
        self.options = {**DEFAULT_OPTIONS, **(options or {})}
        self.timeout = timeout
        self.keep_alive = keep_alive

    def _req(self, path: str, payload: Optional[dict] = None) -> dict:
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(self.host + path, data=data, headers={"Content-Type": "application/json"},
                                     method="GET" if payload is None else "POST")
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            return json.loads(r.read().decode("utf-8"))

    def tags(self) -> list[str]:
        return [m["name"] for m in self._req("/api/tags").get("models", [])]

    def ps(self) -> list[dict]:
        return self._req("/api/ps").get("models", [])

    def version(self) -> str:
        try:
            return str(self._req("/api/version").get("version", "unknown"))
        except Exception:
            return "unknown"

    def digest(self) -> str:
        try:
            for m in self._req("/api/tags").get("models", []):
                if m["name"] in (self.model, f"{self.model}:latest"):
                    return str(m.get("digest", "unknown"))
        except Exception:
            pass
        return "unknown"

    def has_model(self) -> bool:
        names = set(self.tags())
        return self.model in names or f"{self.model}:latest" in names

    def chat(self, messages: list[dict], max_tokens: int = 256, **opt) -> Gen:
        payload = {"model": self.model, "messages": messages, "stream": False, "keep_alive": self.keep_alive,
                   "options": {**self.options, **opt, "num_predict": max_tokens}}
        t0 = time.perf_counter()
        r = self._req("/api/chat", payload)
        return Gen(text=r["message"]["content"], prompt_tokens=int(r.get("prompt_eval_count", 0)),
                   completion_tokens=int(r.get("eval_count", 0)), seconds=time.perf_counter() - t0,
                   gen_seconds=float(r.get("eval_duration", 0)) / 1e9,
                   server_seconds=float(r.get("total_duration", 0)) / 1e9,
                   prompt_eval_seconds=float(r.get("prompt_eval_duration", 0)) / 1e9)


class CachedLLM:
    def __init__(self, inner, cache_dir: str | Path):
        self.inner = inner
        self.model = inner.model
        self.path = Path(cache_dir) / (re.sub(r"[^A-Za-z0-9._-]", "_", inner.model) + ".jsonl")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.mem: dict[str, dict] = {}
        self.hits = self.misses = 0
        if self.path.exists():
            with self.path.open("r", encoding="utf-8") as f:
                for line in f:
                    try:
                        rec = json.loads(line)
                        self.mem[rec["k"]] = rec["v"]
                    except (json.JSONDecodeError, KeyError):
                        continue  # truncated final line after a crash

    def _key(self, messages: list[dict], max_tokens: int, opt: dict) -> str:
        blob = json.dumps({"m": self.model, "x": messages, "n": max_tokens,
                           "o": {**getattr(self.inner, "options", {}), **opt}}, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()

    def chat(self, messages: list[dict], max_tokens: int = 256, **opt) -> Gen:
        k = self._key(messages, max_tokens, opt)
        if k in self.mem:
            self.hits += 1
            return replace(Gen(**self.mem[k]), cached=True)
        self.misses += 1
        g = self.inner.chat(messages, max_tokens=max_tokens, **opt)
        rec = {k: v for k, v in asdict(g).items() if k != "cached"}
        self.mem[k] = rec
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"k": k, "v": rec}, ensure_ascii=False) + "\n")
        return g
