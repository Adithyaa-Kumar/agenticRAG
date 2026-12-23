"""Deterministic, disk-cached LLM access. Every model call in the project goes through this module.

OllamaLLM   : thin HTTP client for a local Ollama server (greedy decoding, fixed seed).
CachedLLM   : wraps any LLM; identical (model, messages, options) never run twice, and the cache
              survives restarts. Repair-set enumeration relies on this to stay cheap and resumable.
"""
from __future__ import annotations

import hashlib
import http.client
import json
import re
import socket
import time
import urllib.error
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
                 timeout: float = 600.0, keep_alive: str = "30m", retries: int = 3):
        self.model = model
        self.host = host.rstrip("/")
        self.options = {**DEFAULT_OPTIONS, **(options or {})}
        self.timeout = timeout
        self.keep_alive = keep_alive
        self.retries = retries

    def _req(self, path: str, payload: Optional[dict] = None) -> dict:
        """HTTP call with retries on connection problems, timeouts, 429 and 5xx (hours-long runs must survive blips)."""
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        last: Optional[BaseException] = None
        for attempt in range(self.retries + 1):
            req = urllib.request.Request(self.host + path, data=data, headers={"Content-Type": "application/json"},
                                         method="GET" if payload is None else "POST")
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    return json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                if e.code < 500 and e.code != 429:
                    raise
                last = e
            except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException, socket.timeout, json.JSONDecodeError) as e:
                last = e
            if attempt < self.retries:
                time.sleep(min(2 ** attempt, 8))
        raise RuntimeError(f"Ollama request {path} failed after {self.retries + 1} attempts: {last!r}")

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
        if "message" not in r:
            raise RuntimeError(f"unexpected Ollama response: {str(r)[:200]}")
        return Gen(text=r["message"]["content"], prompt_tokens=int(r.get("prompt_eval_count", 0)),
                   completion_tokens=int(r.get("eval_count", 0)), seconds=time.perf_counter() - t0,
                   gen_seconds=float(r.get("eval_duration", 0)) / 1e9,
                   server_seconds=float(r.get("total_duration", 0)) / 1e9,
                   prompt_eval_seconds=float(r.get("prompt_eval_duration", 0)) / 1e9)


class CachedLLM:
    def __init__(self, inner, cache_dir: str | Path):
        self.inner = inner
        self.model = inner.model
        mode = "__fresh" if getattr(inner, "keep_alive", "") == "0s" else ""        # fresh-mode outputs are certified history-independent (docs/STAGE_A2_SPEC.md); never mix them with legacy-mode outputs
        self.path = Path(cache_dir) / (re.sub(r"[^A-Za-z0-9._-]", "_", inner.model) + mode + ".jsonl")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.mem: dict[str, dict] = {}
        self.hits = self.misses = 0
        self._check_provenance()
        if self.path.exists():
            with self.path.open("r", encoding="utf-8") as f:
                for line in f:
                    try:
                        rec = json.loads(line)
                        self.mem[rec["k"]] = rec["v"]
                    except (json.JSONDecodeError, KeyError):
                        continue  # truncated final line after a crash

    def _check_provenance(self) -> None:
        """The cache is only valid for the exact model build that produced it: refuse to mix digests."""
        dig = getattr(self.inner, "digest", None)
        digest = dig() if callable(dig) else "unknown"
        if digest in ("", "unknown", None):
            return
        meta = self.path.with_suffix(".meta.json")
        if meta.exists():
            old = json.loads(meta.read_text(encoding="utf-8")).get("digest")
            if old and old != digest:
                raise RuntimeError(f"model digest changed for '{self.model}' (cache {str(old)[:12]} vs now {digest[:12]}); "
                                   f"cached outputs are invalid for this build. Move {self.path.name} aside or use a new cache dir.")
        else:
            meta.write_text(json.dumps({"model": self.model, "digest": digest}, indent=2), encoding="utf-8")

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
        if not g.text.strip() and g.completion_tokens == 0:
            return g          # an empty generation is a failure, not a result: never cache it
        rec = {k: v for k, v in asdict(g).items() if k != "cached"}
        self.mem[k] = rec
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"k": k, "v": rec}, ensure_ascii=False) + "\n")
        return g


def make_llm(tag: str, host: str = "http://127.0.0.1:11434", options: Optional[dict] = None, cache_dir: str | Path = "results/cache", mode: str = "fresh") -> "CachedLLM":
    """Project entry point for all stages after A2. mode='fresh' unloads the model after every request (certified history-independent, ~9.5x slower);
    mode='legacy' is the old warm server (outputs depend on request history; kept only to read old caches)."""
    if mode not in ("fresh", "legacy"):
        raise ValueError(mode)
    return CachedLLM(OllamaLLM(tag, host=host, options=options, keep_alive="0s" if mode == "fresh" else "30m"), cache_dir)
