"""Stage 3 — Translation budget check.

The translation itself is a Claude-in-the-loop step (naturalness,
technical-term preservation, idiom flags -- see
remotion_translate_remake_spec.md Stage 3). This script only validates
the resulting transcript_en.json against the per-segment word-count
timing budget.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.common import io_utils, timing_utils


def check_translation_budget(
    transcript_en_path: str, words_per_second: float = 2.5, tolerance: float = 0.15
) -> dict:
    segments = io_utils.read_json(transcript_en_path)
    results = []
    all_ok = True
    required_keys = {"start_s", "text", "target_duration_s"}

    for i, segment in enumerate(segments):
        missing = required_keys - segment.keys()
        if missing:
            # transcript_en.json is hand/LLM-authored, so a missing key is an
            # expected failure mode -- report it, don't surface a raw KeyError.
            raise ValueError(
                f"transcript_en.json segment {i} is missing required keys: {sorted(missing)}"
            )
        report = timing_utils.validate_segment_budget(
            segment["text"], segment["target_duration_s"], words_per_second, tolerance
        )
        report["start_s"] = segment["start_s"]
        results.append(report)
        if not report["ok"]:
            all_ok = False

    return {"all_ok": all_ok, "segments": results}


def main():
    parser = argparse.ArgumentParser(description="Stage 3: validate transcript_en.json against the timing budget")
    parser.add_argument("--transcript", default="transcript_en.json")
    parser.add_argument("--words-per-second", type=float, default=2.5)
    parser.add_argument("--tolerance", type=float, default=0.15)
    args = parser.parse_args()

    report = check_translation_budget(args.transcript, args.words_per_second, args.tolerance)
    for seg in report["segments"]:
        status = "OK" if seg["ok"] else "OVER BUDGET"
        print(f"[{status}] start={seg['start_s']}s target={seg['target_duration_s']}s "
              f"estimated={seg['estimated_duration_s']:.2f}s delta={seg['delta_pct']:+.1f}%")

    if not report["all_ok"]:
        print("\nOne or more segments are outside the +/-15% budget. Edit transcript_en.json and re-run.")
        sys.exit(1)
    print("\nAll segments within budget.")


if __name__ == "__main__":
    main()
