"""End-to-end checks for JSON inside generated HTML."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def test_semicolons_inside_data(tmp_path):
    data = {
        "questions": [{"question": 'What does printf("a;b"); do?', "options": {}}],
        "chapters": ["C; basics"],
    }
    source = tmp_path / "bank.json"
    source.write_text(json.dumps(data), encoding="utf8")
    output = tmp_path / "quiz.html"
    cmd = [sys.executable, str(ROOT / "scripts/build_html.py")]
    subprocess.run(cmd + ["--data", str(source), "--template", str(ROOT / "templates/fluent.html"),
                          "--output", str(output)], check=True)
    subprocess.run(cmd + ["--check", str(output)], check=True)

    # A valid JSON prefix followed by junk must still be rejected.
    html = output.read_text(encoding="utf8")
    output.write_text(html.replace('C; basics"]}', 'C; basics"]}oops'), encoding="utf8")
    result = subprocess.run(cmd + ["--check", str(output)], capture_output=True)
    assert result.returncode == 1
    assert b"DATA JSON invalid" in result.stdout
