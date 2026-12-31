import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import equal_passages as E  # noqa: E402
import title_anchor_agents as A  # noqa: E402


def test_names_are_cleaned_as_in_the_paper(tmp_path, monkeypatch):
    monkeypatch.setattr(E, "DATA", tmp_path)
    (tmp_path / "names.json").write_text(json.dumps([[["Jane  ROE", "PERSON"], ["1999", "DATE"], ["X", "ORG"], ["jane roe", "ORG"]], []]))
    assert A.names(["a", "b"]) == [["jane roe"], []]


def test_names_of_another_collection_are_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(E, "DATA", tmp_path)
    (tmp_path / "names.json").write_text("[[]]")
    with pytest.raises(SystemExit, match="does not belong"):
        A.names(["a", "b"])


def test_arms_shared_with_the_earlier_run_come_first_and_keep_their_meaning():
    assert list(A.ARMS)[:4] == ["plain", "plain+", "own", "own+"] and set(A.ROWS) <= set(E.SYSTEMS)
