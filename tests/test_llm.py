"""Offline tests: OllamaLLM against a local fake server, plus the disk cache."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from rsets.llm import CachedLLM, OllamaLLM


class Fake(BaseHTTPRequestHandler):
    calls = 0

    def _send(self, obj):
        b = json.dumps(obj).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        if self.path == "/api/tags":
            self._send({"models": [{"name": "fake:latest", "digest": "abc123"}, {"name": "other:7b"}]})
        elif self.path == "/api/version":
            self._send({"version": "0.0.0-test"})
        elif self.path == "/api/ps":
            self._send({"models": [{"name": "fake:latest", "size": 100, "size_vram": 95}]})
        else:
            self.send_error(404)

    def do_POST(self):
        Fake.calls += 1
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert body["options"]["temperature"] == 0.0 and body["options"]["top_k"] == 1
        self._send({"message": {"content": "echo:" + body["messages"][-1]["content"]},
                    "prompt_eval_count": 5, "eval_count": 4, "eval_duration": 2_000_000_000,
                    "total_duration": 3_000_000_000, "prompt_eval_duration": 500_000_000})

    def log_message(self, *a):
        pass


@pytest.fixture()
def server():
    Fake.calls = 0
    s = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_address[1]}"
    s.shutdown()


MSG = [{"role": "user", "content": "hi"}]


def test_ollama_chat_and_introspection(server):
    llm = OllamaLLM("fake", host=server)
    g = llm.chat(MSG, max_tokens=8)
    assert g.text == "echo:hi" and g.completion_tokens == 4 and g.gen_tps == pytest.approx(2.0)
    assert g.server_seconds == pytest.approx(3.0) and g.prompt_eval_seconds == pytest.approx(0.5)
    assert llm.has_model() and not OllamaLLM("missing", host=server).has_model()
    assert llm.ps()[0]["size_vram"] == 95
    assert llm.version() == "0.0.0-test"
    assert llm.digest() == "abc123" and OllamaLLM("missing", host=server).digest() == "unknown"


def test_cache_hits_persist_and_survive_corruption(server, tmp_path):
    inner = OllamaLLM("fake", host=server)
    c = CachedLLM(inner, tmp_path)
    a, b = c.chat(MSG), c.chat(MSG)
    assert not a.cached and b.cached and b.text == a.text and Fake.calls == 1
    assert b.server_seconds == pytest.approx(3.0)                  # timing fields survive the cache
    c.chat(MSG, max_tokens=7)                       # different params -> different key
    assert Fake.calls == 2
    with c.path.open("a", encoding="utf-8") as f:   # simulate a crash mid-write
        f.write('{"k": "broken')
    c2 = CachedLLM(inner, tmp_path)
    assert c2.chat(MSG).cached and Fake.calls == 2


# ---- retries, empty outputs, provenance
class Flaky(BaseHTTPRequestHandler):
    fails = 0
    calls = 0

    def do_POST(self):
        Flaky.calls += 1
        self.rfile.read(int(self.headers["Content-Length"]))
        if Flaky.calls <= Flaky.fails:
            self.send_response(503); self.send_header("Content-Length", "0"); self.end_headers(); return
        b = json.dumps({"message": {"content": "ok"}, "prompt_eval_count": 1, "eval_count": 1}).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def log_message(self, *a):
        pass


@pytest.fixture()
def flaky_server():
    s = ThreadingHTTPServer(("127.0.0.1", 0), Flaky)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_address[1]}"
    s.shutdown()


def test_retries_then_succeeds_and_gives_up(flaky_server, monkeypatch):
    monkeypatch.setattr("rsets.llm.time.sleep", lambda *_: None)
    Flaky.calls, Flaky.fails = 0, 2
    assert OllamaLLM("m", host=flaky_server, retries=3).chat(MSG).text == "ok" and Flaky.calls == 3
    Flaky.calls, Flaky.fails = 0, 99
    with pytest.raises(RuntimeError, match="failed after 3 attempts"):
        OllamaLLM("m", host=flaky_server, retries=2).chat(MSG)


class Stub:
    model = "stub"
    options = {}

    def __init__(self, text="x", toks=1, digest="d1"):
        self.text, self.toks, self._d, self.calls = text, toks, digest, 0

    def digest(self):
        return self._d

    def chat(self, messages, max_tokens=256, **opt):
        self.calls += 1
        from rsets.llm import Gen
        return Gen(text=self.text, completion_tokens=self.toks)


def test_empty_generation_is_not_cached(tmp_path):
    inner = Stub(text="", toks=0)
    c = CachedLLM(inner, tmp_path)
    c.chat(MSG); c.chat(MSG)
    assert inner.calls == 2 and not c.path.exists() or c.path.read_text() == ""


def test_cache_refuses_a_different_model_build(tmp_path):
    CachedLLM(Stub(digest="aaa"), tmp_path).chat(MSG)
    CachedLLM(Stub(digest="aaa"), tmp_path)                       # same build: fine
    with pytest.raises(RuntimeError, match="digest changed"):
        CachedLLM(Stub(digest="bbb"), tmp_path)
    CachedLLM(Stub(digest="unknown"), tmp_path)                   # unknown digest never blocks
