from scripts import stage6_visual_map_helper
from scripts.common import io_utils


def _write_blocks(tmp_path, ids):
    path = tmp_path / "script_blocks.json"
    io_utils.write_json(path, [{"id": i, "text_en": "x", "visual_ref_frame": "frame_001", "target_duration_s": 1.0} for i in ids])
    return path


def test_validate_visual_map_passes_when_every_block_covered(tmp_path):
    blocks_path = _write_blocks(tmp_path, ["block_00", "block_01"])
    visual_map_path = tmp_path / "visual_map.json"
    io_utils.write_json(visual_map_path, [
        {"block_id": "block_00", "frame_ref": "frame_001", "subject": "turbine", "composition_notes": "n", "elements": ["background"]},
        {"block_id": "block_01", "frame_ref": "frame_002", "subject": "compressor", "composition_notes": "n", "elements": ["background"]},
    ])

    report = stage6_visual_map_helper.validate_visual_map(str(visual_map_path), str(blocks_path))

    assert report == {"ok": True, "errors": []}


def test_validate_visual_map_flags_missing_and_extra_blocks(tmp_path):
    blocks_path = _write_blocks(tmp_path, ["block_00", "block_01"])
    visual_map_path = tmp_path / "visual_map.json"
    io_utils.write_json(visual_map_path, [
        {"block_id": "block_00", "frame_ref": "frame_001", "subject": "turbine", "composition_notes": "n", "elements": []},
        {"block_id": "block_99", "frame_ref": "frame_099", "subject": "x", "composition_notes": "n", "elements": []},
    ])

    report = stage6_visual_map_helper.validate_visual_map(str(visual_map_path), str(blocks_path))

    assert report["ok"] is False
    assert any("block_01" in e for e in report["errors"])
    assert any("block_99" in e for e in report["errors"])


def test_validate_visual_map_flags_duplicate_block_ids(tmp_path):
    blocks_path = _write_blocks(tmp_path, ["block_00"])
    visual_map_path = tmp_path / "visual_map.json"
    io_utils.write_json(visual_map_path, [
        {"block_id": "block_00", "frame_ref": "frame_001", "subject": "turbine", "composition_notes": "n", "elements": []},
        {"block_id": "block_00", "frame_ref": "frame_002", "subject": "copy-paste", "composition_notes": "n", "elements": []},
    ])

    report = stage6_visual_map_helper.validate_visual_map(str(visual_map_path), str(blocks_path))

    assert report["ok"] is False
    assert any("Duplicate" in e and "block_00" in e for e in report["errors"])


def test_validate_visual_map_flags_missing_keys(tmp_path):
    blocks_path = _write_blocks(tmp_path, ["block_00"])
    visual_map_path = tmp_path / "visual_map.json"
    io_utils.write_json(visual_map_path, [{"block_id": "block_00", "frame_ref": "frame_001"}])

    report = stage6_visual_map_helper.validate_visual_map(str(visual_map_path), str(blocks_path))

    assert report["ok"] is False
    assert any("subject" in e for e in report["errors"])
