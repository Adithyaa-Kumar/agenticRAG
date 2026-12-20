"""A tiny deterministic world for tests: synthetic queries plus a simulated Ollama whose arbiter takes a majority vote of the findings."""
from __future__ import annotations

import json
import re
import threading
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from rsets.llm import Gen

NAMES = ["Alpha", "Beta", "Gamma", "Delta", "Epsilon", "Zeta", "Eta", "Theta", "Iota", "Kappa", "Lambda", "Omicron"]
SUBJ = re.compile(r"([A-Z][a-z]+ (?:Corp|Inc|Group)) announced the")


def make_world(n: int = 40) -> list[dict]:
    qs = []
    for i in range(n):
        name, adj = f"{NAMES[i % len(NAMES)]} Corp", f"w{i:03d}x"
        facts = [f"{name} announced the {adj} merger of w{i:03d}a and w{i:03d}b.", f"The {adj} merger was approved on Tuesday by regulators of region{i}.",
                 f"Analysts said the {adj} merger creates value for holders{i}."]
        qs.append({"query": f"Who announced the {adj} merger?", "answer": name, "question_type": "inference_query",
                   "evidence_list": [{"fact": f, "url": f"http://news/{i}", "title": f"t{i}", "source": "S"} for f in facts]})
    return qs


def sim_reply(messages: list[dict]) -> str:
    system, user = messages[0]["content"], messages[1]["content"]
    if system.startswith(("You are a research specialist", "You read evidence snippets")):
        adj = re.search(r"the (\w+) merger", user.split("Evidence:")[0]).group(1)
        for line in user.split("Evidence:")[1].splitlines():
            if line.startswith("- ") and f"announced the {adj} merger" in line:
                return line[2:]
        return "NONE"
    if system.startswith("You are the final decision maker"):
        subs = [m.group(1) for m in (SUBJ.search(l) for l in user.splitlines()) if m]
        return Counter(subs).most_common(1)[0][0] if subs else "UNKNOWN"
    prefix = ("Per reports, " if "news-style" in system else "It is stated that " if "formal" in system else "According to sources, " if "word order" in system else "As reported, ")
    return prefix + user


class SimLLM:
    model = "sim"
    options: dict = {}

    def __init__(self):
        self.calls = 0

    def digest(self) -> str:
        return "simdigest"

    def chat(self, messages, max_tokens=256, **opt):
        self.calls += 1
        return Gen(text=sim_reply(messages), completion_tokens=5)


class _H(BaseHTTPRequestHandler):
    def _send(self, obj):
        b = json.dumps(obj).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        self._send({"/api/tags": {"models": [{"name": "sim:latest", "digest": "simdigest"}]}, "/api/version": {"version": "0.0.0-sim"},
                    "/api/ps": {"models": [{"name": "sim:latest", "size": 100, "size_vram": 100}]}}.get(self.path, {}))

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self._send({"message": {"content": sim_reply(body["messages"])}, "prompt_eval_count": 5, "eval_count": 5, "eval_duration": 10**8,
                    "total_duration": 2 * 10**8, "prompt_eval_duration": 10**7})

    def log_message(self, *a):
        pass


def start_server() -> tuple[ThreadingHTTPServer, str]:
    s = ThreadingHTTPServer(("127.0.0.1", 0), _H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, f"http://127.0.0.1:{s.server_address[1]}"
