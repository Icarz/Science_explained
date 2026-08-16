import pytest

from scripts.common import timing_utils


def test_seconds_to_frames_rounds_to_nearest():
    assert timing_utils.seconds_to_frames(1.0, 30) == 30
    assert timing_utils.seconds_to_frames(0.4, 30) == 12
    assert timing_utils.seconds_to_frames(0.325, 30) == 10  # 9.75 rounds to 10


def test_estimate_duration_s_uses_words_per_second():
    text = "one two three four five"  # 5 words
    assert timing_utils.estimate_duration_s(text, words_per_second=2.5) == pytest.approx(2.0)


def test_validate_segment_budget_within_tolerance_is_ok():
    # 5 words / 2.5 wps = 2.0s estimated, target 2.0s -> delta 0%
    result = timing_utils.validate_segment_budget("one two three four five", target_duration_s=2.0)
    assert result["ok"] is True
    assert result["estimated_duration_s"] == pytest.approx(2.0)
    assert result["delta_pct"] == pytest.approx(0.0)


def test_validate_segment_budget_outside_tolerance_fails():
    # 10 words / 2.5 wps = 4.0s estimated, target 2.0s -> delta +100%
    result = timing_utils.validate_segment_budget(
        "one two three four five six seven eight nine ten", target_duration_s=2.0
    )
    assert result["ok"] is False
    assert result["delta_pct"] == pytest.approx(100.0)


def test_validate_segment_budget_rejects_nonpositive_target():
    with pytest.raises(ValueError):
        timing_utils.validate_segment_budget("hello", target_duration_s=0)


def test_compute_timing_single_block():
    timing = timing_utils.compute_timing(
        block_order=["block_00"],
        block_durations_s={"block_00": 2.0},
        fps=30,
    )
    # lead_in 0.4s -> frame 12; block is 2.0s -> 60 frames
    assert timing["starts"]["block_00"] == 12
    assert timing["frames"]["block_00"] == 60
    assert timing["fps"] == 30
    # total = lead_in(0.4) + block(2.0) + tail(0.6) = 3.0s -> 90 frames
    assert timing["total_frames"] == 90


def test_compute_timing_multiple_blocks_include_gaps():
    timing = timing_utils.compute_timing(
        block_order=["a", "b"],
        block_durations_s={"a": 1.0, "b": 1.0},
        fps=30,
        gap_s=0.325,
        lead_in_s=0.4,
        tail_s=0.6,
    )
    assert timing["starts"]["a"] == timing_utils.seconds_to_frames(0.4, 30)
    expected_b_start_s = 0.4 + 1.0 + 0.325
    assert timing["starts"]["b"] == timing_utils.seconds_to_frames(expected_b_start_s, 30)
    total_s = 0.4 + 1.0 + 0.325 + 1.0 + 0.6
    assert timing["total_frames"] == timing_utils.seconds_to_frames(total_s, 30)
