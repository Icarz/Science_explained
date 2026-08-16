# tests/test_stage4_segment_script.py
import pytest

from scripts import stage4_segment_script
from scripts.common import io_utils


def _write_fixtures(tmp_path, segment_durations):
    transcript = []
    cuts = []
    cursor = 0.0
    for i, dur in enumerate(segment_durations):
        transcript.append({
            "start_s": cursor, "end_s": cursor + dur,
            "text": f"segment {i} text", "target_duration_s": dur,
        })
        cuts.append({"timestamp_s": cursor, "frame_number": i + 1})
        cursor += dur

    transcript_path = tmp_path / "transcript_en.json"
    cuts_path = tmp_path / "scene_cuts.json"
    io_utils.write_json(transcript_path, transcript)
    io_utils.write_json(cuts_path, cuts)
    return transcript_path, cuts_path


def test_segment_script_maps_transcript_to_scene_cuts_1to1(tmp_path):
    transcript_path, cuts_path = _write_fixtures(tmp_path, [20.0, 20.0])  # total 40s, in range
    output_path = tmp_path / "script_blocks.json"

    blocks = stage4_segment_script.segment_script(str(transcript_path), str(cuts_path), str(output_path))

    assert len(blocks) == 2
    assert blocks[0]["id"] == "block_00"
    assert blocks[0]["visual_ref_frame"] == "frame_001"
    assert blocks[0]["text_en"] == "segment 0 text"
    assert output_path.exists()


def test_segment_script_raises_when_total_duration_too_short(tmp_path):
    transcript_path, cuts_path = _write_fixtures(tmp_path, [5.0])  # total 5s, below 30s minimum

    with pytest.raises(ValueError, match="outside target range"):
        stage4_segment_script.segment_script(str(transcript_path), str(cuts_path), str(tmp_path / "out.json"))


def test_segment_script_raises_on_count_mismatch(tmp_path):
    transcript_path, cuts_path = _write_fixtures(tmp_path, [20.0, 20.0])
    cuts = io_utils.read_json(cuts_path)
    io_utils.write_json(cuts_path, cuts[:1])  # drop one cut so counts mismatch

    with pytest.raises(ValueError, match="mismatch"):
        stage4_segment_script.segment_script(str(transcript_path), str(cuts_path), str(tmp_path / "out.json"))
