"""Frame/duration math shared across pipeline stages.

All values are Python floats/ints; frame counts always come from
seconds_to_frames() so rounding is consistent everywhere.
"""


def seconds_to_frames(seconds: float, fps: int) -> int:
    return round(seconds * fps)


def estimate_duration_s(text: str, words_per_second: float = 2.5) -> float:
    word_count = len(text.split())
    return word_count / words_per_second


def validate_segment_budget(
    text: str,
    target_duration_s: float,
    words_per_second: float = 2.5,
    tolerance: float = 0.15,
) -> dict:
    if target_duration_s <= 0:
        raise ValueError("target_duration_s must be positive")

    estimated = estimate_duration_s(text, words_per_second)
    delta_pct = ((estimated - target_duration_s) / target_duration_s) * 100
    ok = abs(delta_pct) <= tolerance * 100

    return {
        "estimated_duration_s": estimated,
        "target_duration_s": target_duration_s,
        "delta_pct": delta_pct,
        "ok": ok,
    }


def compute_timing(
    block_order: list[str],
    block_durations_s: dict[str, float],
    fps: int,
    gap_s: float = 0.325,
    lead_in_s: float = 0.4,
    tail_s: float = 0.6,
) -> dict:
    frames: dict[str, int] = {}
    starts: dict[str, int] = {}
    cursor_s = lead_in_s

    for block_id in block_order:
        duration_s = block_durations_s[block_id]
        starts[block_id] = seconds_to_frames(cursor_s, fps)
        frames[block_id] = seconds_to_frames(duration_s, fps)
        cursor_s += duration_s + gap_s

    total_s = cursor_s - gap_s + tail_s  # drop the trailing gap added after the last block
    total_frames = seconds_to_frames(total_s, fps)

    return {"frames": frames, "starts": starts, "total_frames": total_frames, "fps": fps}
