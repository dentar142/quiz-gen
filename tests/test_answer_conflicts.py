"""CLI coverage for first-wins duplicate handling."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from common import question_hash

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run_cli(script, *args):
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *args],
        check=True, capture_output=True, encoding="utf-8",
        env={**os.environ, "PYTHONUTF8": "1"},
    )


def write_bank(path, *questions):
    path.write_text(json.dumps({"questions": questions}), encoding="utf-8")
    return path


def test_merge_warns_before_renumbering_only_with_dedup(tmp_path):
    first = dict(id=91, question="Example?", type="single",
                 options={"A": "One", "B": "Two"}, answer="A")
    second = dict(first, id=92, answer="B")
    a = write_bank(tmp_path / "a.json", first)
    b = write_bank(tmp_path / "b.json", second)
    out = tmp_path / "merged.json"
    args = ("merge.py", "--inputs", a, b, "--output", out)

    assert not run_cli(*args).stderr
    assert len(json.loads(out.read_text(encoding="utf-8"))["questions"]) == 2
    warning = run_cli(*args, "--dedup").stderr
    assert "answer conflict" in warning
    assert "source=s1 id=91" in warning and "source=s2 id=92" in warning
    questions = json.loads(out.read_text(encoding="utf-8"))["questions"]
    assert questions == [dict(first, source_id="s1", id=1, qhash=question_hash(first))]


@pytest.mark.parametrize("kind,first,second,conflict", [
    ("multi", "AB", "BA", False),
    ("multi", "AB", "AC", True),
    ("fill", ["New York", "NY"], ["ny", " NEW  york "], False),
    ("fill", ["New York", "NY"], ["NY"], True),
    ("short", ["One"], ["Two"], True),
])
def test_dedupe_reports_before_apply(tmp_path, kind, first, second, conflict):
    q = dict(id=7, type=kind, question="Example?", answer=first)
    if kind == "multi":
        q["options"] = {"A": "One", "B": "Two", "C": "Three"}
    path = write_bank(tmp_path / "bank.json", q, dict(q, id=8, answer=second))
    original = path.read_bytes()
    args = ("dedupe.py", "--input", path)
    preview = run_cli(*args)
    assert path.read_bytes() == original
    assert ("answer conflict" in preview.stderr) == conflict
    assert run_cli(*args, "--apply").stderr == preview.stderr
    assert json.loads(path.read_text(encoding="utf-8"))["questions"] == [dict(q, id=1)]


def test_same_answer_different_types(tmp_path):
    first = dict(id=1, question="Example?", type="fill", answer=["One"])
    second = dict(first, id=2, type="short")
    path = write_bank(tmp_path / "bank.json", first, second)
    assert "type mismatch" in run_cli("dedupe.py", "--input", path).stderr
