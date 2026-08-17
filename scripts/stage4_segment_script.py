"""Stage 4 — Script Segmentation.

One transcript segment = one scene cut = one Remotion Sequence.
Enforces the 30-60s Shorts duration target by refusing to proceed
(rather than silently compressing narration speed) if out of range.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.common import io_utils


def segment_script(
    transcript_en_path: str,
    scene_cuts_path: str,
    output_path: str = "script_blocks.json",
    target_min_s: float = 30,
    target_max_s: float = 60,
) -> list[dict]:
    transcript = io_utils.read_json(transcript_en_path)
    cuts = io_utils.read_json(scene_cuts_path)

    if len(transcript) != len(cuts):
        transcript_summary = "\n".join(
            f"  transcript[{i}]: {seg['start_s']:.1f}s-{seg['end_s']:.1f}s \"{seg['text'][:40]}\""
            for i, seg in enumerate(transcript)
        )
        cuts_summary = "\n".join(
            f"  cut[{i}]: {c['timestamp_s']:.1f}s (frame {c['frame_number']})"
            for i, c in enumerate(cuts)
        )
        raise ValueError(
            f"Segment count mismatch: {len(transcript)} transcript segments vs {len(cuts)} scene cuts.\n"
            f"Segments must map 1:1 -- reconcile by hand-editing transcript_en.json and/or "
            f"frames/scene_cuts.json until they align.\n\nTranscript segments:\n{transcript_summary}\n\n"
            f"Scene cuts:\n{cuts_summary}"
        )

    blocks = []
    total_duration_s = 0.0
    for i, (segment, cut) in enumerate(zip(transcript, cuts)):
        duration = segment["target_duration_s"]
        total_duration_s += duration
        blocks.append({
            "id": f"block_{i:02d}",
            "text_en": segment["text"],
            "visual_ref_frame": f"frame_{cut['frame_number']:03d}",
            "target_duration_s": duration,
        })

    if not (target_min_s <= total_duration_s <= target_max_s):
        raise ValueError(
            f"Total duration {total_duration_s:.1f}s is outside target range "
            f"{target_min_s}-{target_max_s}s. Cut segments in transcript_en.json rather than "
            "compressing narration speed."
        )

    io_utils.write_json(output_path, blocks)
    return blocks


def main():
    parser = argparse.ArgumentParser(description="Stage 4: segment the translated transcript into script blocks")
    parser.add_argument("--transcript", default="transcript_en.json")
    parser.add_argument("--scene-cuts", default="frames/scene_cuts.json")
    parser.add_argument("--output", default="script_blocks.json")
    parser.add_argument("--target-min-s", type=float, default=30)
    parser.add_argument("--target-max-s", type=float, default=60)
    args = parser.parse_args()

    blocks = segment_script(
        args.transcript, args.scene_cuts, args.output, args.target_min_s, args.target_max_s
    )
    print(f"Wrote {len(blocks)} blocks to {args.output}")


if __name__ == "__main__":
    main()
