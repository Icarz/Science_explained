import pytest

from scripts import stage8_rights_gate


def test_read_gate_defaults_to_not_cleared_when_file_missing(tmp_path):
    gate = stage8_rights_gate.read_gate(str(tmp_path / "rights_gate.json"))
    assert gate == {"cleared": False, "note": None, "timestamp": None}


def test_clear_gate_requires_a_note(tmp_path):
    with pytest.raises(ValueError):
        stage8_rights_gate.clear_gate("   ", str(tmp_path / "rights_gate.json"))


def test_clear_gate_writes_cleared_true_with_note_and_timestamp(tmp_path):
    path = tmp_path / "rights_gate.json"

    result = stage8_rights_gate.clear_gate("Internal reference only, not publishing.", str(path))

    assert result["cleared"] is True
    assert result["note"] == "Internal reference only, not publishing."
    assert result["timestamp"]  # non-empty ISO timestamp
    assert stage8_rights_gate.read_gate(str(path)) == result
