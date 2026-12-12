from rsets.config import load_models, resolve_model


def test_alias_and_literal(tmp_path):
    p = tmp_path / "m.yaml"
    p.write_text("models:\n  primary: qwen2.5:7b\n  dev: qwen2.5:3b\n")
    assert resolve_model("primary", p) == "qwen2.5:7b"
    assert resolve_model("llama3.1:8b", p) == "llama3.1:8b"
    assert load_models(p)["models"]["dev"] == "qwen2.5:3b"


def test_shipped_config_has_required_aliases():
    assert {"primary", "dev", "replication", "judge_dev"} <= set(load_models()["models"])
