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
