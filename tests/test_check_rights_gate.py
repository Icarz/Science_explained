"""Tests that scripts/checkRightsGate.js -- the npm "prerender" hook that is
the pipeline's only hard block on rendering -- actually blocks.

checkRightsGate.js resolves rights_gate.json relative to its own location
(__dirname/..), i.e. always the real project root, never the CWD. These
tests therefore operate on the real project-root file and save/restore any
pre-existing state so they stay non-destructive.
"""
import json
import subprocess
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).parent.parent
GATE_PATH = PROJECT_ROOT / "rights_gate.json"
CHECK_SCRIPT = PROJECT_ROOT / "scripts" / "checkRightsGate.js"


@pytest.fixture
def clean_gate_state():
    original = GATE_PATH.read_text(encoding="utf-8") if GATE_PATH.exists() else None
    if GATE_PATH.exists():
        GATE_PATH.unlink()
    yield
    if GATE_PATH.exists():
        GATE_PATH.unlink()
    if original is not None:
        GATE_PATH.write_text(original, encoding="utf-8")


def _run_check():
    return subprocess.run(
        ["node", str(CHECK_SCRIPT)],
        cwd=PROJECT_ROOT, capture_output=True, text=True,
    )


def test_check_rights_gate_blocks_when_no_gate_file(clean_gate_state):
    result = _run_check()
    assert result.returncode == 1
    assert "rights gate not cleared" in result.stderr.lower()


def test_check_rights_gate_blocks_when_gate_not_cleared(clean_gate_state):
    GATE_PATH.write_text(
        json.dumps({"cleared": False, "note": None, "timestamp": None}),
        encoding="utf-8",
    )
    result = _run_check()
    assert result.returncode == 1
    assert "rights gate not cleared" in result.stderr.lower()


def test_check_rights_gate_passes_when_cleared(clean_gate_state):
    GATE_PATH.write_text(
        json.dumps({
            "cleared": True,
            "note": "test",
            "timestamp": "2026-01-01T00:00:00+00:00",
        }),
        encoding="utf-8",
    )
    result = _run_check()
    assert result.returncode == 0
    assert "rights gate cleared" in result.stdout.lower()
