import json

from scripts.common import io_utils


def test_write_json_then_read_json_round_trips(tmp_path):
    path = tmp_path / "nested" / "data.json"
    payload = {"id": "block_00", "target_duration_s": 2.0, "elements": ["a", "b"]}

    io_utils.write_json(path, payload)
    result = io_utils.read_json(path)

    assert result == payload


def test_write_json_creates_parent_directories(tmp_path):
    path = tmp_path / "does" / "not" / "exist" / "out.json"

    io_utils.write_json(path, {"ok": True})

    assert path.exists()


def test_write_json_is_human_readable(tmp_path):
    path = tmp_path / "out.json"

    io_utils.write_json(path, {"a": 1})

    text = path.read_text()
    assert "\n" in text  # indented, not a single line
    assert json.loads(text) == {"a": 1}
