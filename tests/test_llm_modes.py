from rsets.llm import CachedLLM, Gen, make_llm


class Fake:
    model = "m:1"

    def __init__(self, keep_alive=None):
        if keep_alive is not None:
            self.keep_alive = keep_alive

    def chat(self, messages, max_tokens=8, **o):
        return Gen(text="x")


def test_fresh_and_legacy_caches_are_separate_files(tmp_path):
    assert CachedLLM(Fake("0s"), tmp_path).path.name == "m_1__fresh.jsonl"
    assert CachedLLM(Fake("30m"), tmp_path).path.name == "m_1.jsonl"
    assert CachedLLM(Fake(), tmp_path).path.name == "m_1.jsonl"


def test_make_llm_modes(tmp_path):
    assert make_llm("m:1", cache_dir=tmp_path).inner.keep_alive == "0s"
    assert make_llm("m:1", cache_dir=tmp_path, mode="legacy").inner.keep_alive == "30m"
