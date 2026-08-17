import pytest

from scripts import stage3_translate_helper
from scripts.common import io_utils


def test_check_translation_budget_flags_segment_over_budget(tmp_path):
    transcript_path = tmp_path / "transcript_en.json"
    io_utils.write_json(transcript_path, [
        {"start_s": 0.0, "end_s": 2.0, "text": "one two three four five", "target_duration_s": 2.0},
        {
            "start_s": 2.0, "end_s": 4.0,
            "text": "one two three four five six seven eight nine ten",
            "target_duration_s": 2.0,
        },
    ])

    report = stage3_translate_helper.check_translation_budget(str(transcript_path))

    assert report["all_ok"] is False
    assert report["segments"][0]["ok"] is True
    assert report["segments"][1]["ok"] is False
    assert report["segments"][0]["start_s"] == 0.0
    assert report["segments"][1]["start_s"] == 2.0


def test_check_translation_budget_all_within_tolerance(tmp_path):
    transcript_path = tmp_path / "transcript_en.json"
    io_utils.write_json(transcript_path, [
        {"start_s": 0.0, "end_s": 2.0, "text": "one two three four five", "target_duration_s": 2.0},
    ])

    report = stage3_translate_helper.check_translation_budget(str(transcript_path))

    assert report["all_ok"] is True


def test_check_translation_budget_raises_on_segment_missing_required_key(tmp_path):
    transcript_path = tmp_path / "transcript_en.json"
    io_utils.write_json(transcript_path, [
        {"start_s": 0.0, "end_s": 2.0, "text": "one two three four five", "target_duration_s": 2.0},
        {"start_s": 2.0, "end_s": 4.0, "text": "no target duration here"},
    ])

    with pytest.raises(ValueError, match="missing required keys"):
        stage3_translate_helper.check_translation_budget(str(transcript_path))
