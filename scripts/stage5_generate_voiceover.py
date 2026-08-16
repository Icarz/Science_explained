# scripts/stage5_generate_voiceover.py
"""Stage 5 — Voiceover Generation.

--placeholder mode (default, no API key required): generates a silent
clip of each block's target duration, measures the *real* duration
via ffprobe (never trusts the target -- per spec), and assembles the
full narration track with the spec's gap timings. This is what lets
Stages 6-9 be built and tested before an ElevenLabs key exists.

--elevenlabs mode: real TTS call, requires ELEVENLABS_API_KEY. Stubbed
here (raises with setup instructions) -- fill in the API call once a
key is available; the timing/concat math is identical either way.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.common import ffmpeg_utils, io_utils, timing_utils


def generate_placeholder_voiceover(
    script_blocks_path: str,
    audio_dir: str = "public/audio",
    output_wav: str = "public/audio/full_narration.wav",
    timing_path: str = "timing.json",
    fps: int = 30,
    gap_s: float = 0.325,
    lead_in_s: float = 0.4,
    tail_s: float = 0.6,
) -> dict:
    blocks = io_utils.read_json(script_blocks_path)
    os.makedirs(audio_dir, exist_ok=True)

    block_paths = []
    measured_durations = {}
    for block in blocks:
        path = os.path.join(audio_dir, f"{block['id']}.wav")
        ffmpeg_utils.generate_silence(block["target_duration_s"], path)
        # Per spec: measure the real clip duration, don't trust the target.
        measured_durations[block["id"]] = ffmpeg_utils.ffprobe_duration(path)
        block_paths.append(path)

    ffmpeg_utils.concat_audio_with_gaps(block_paths, output_wav, gap_s, lead_in_s, tail_s)

    block_order = [b["id"] for b in blocks]
    timing = timing_utils.compute_timing(block_order, measured_durations, fps, gap_s, lead_in_s, tail_s)
    io_utils.write_json(timing_path, timing)
    return timing


def generate_elevenlabs_voiceover(script_blocks_path: str, **kwargs) -> dict:
    if not os.environ.get("ELEVENLABS_API_KEY"):
        raise RuntimeError(
            "ELEVENLABS_API_KEY is not set. Get a key from your ElevenLabs account "
            "(Starter plan, ~$6/mo per the spec), then: "
            "export ELEVENLABS_API_KEY=... (or set it in .env) and re-run with --mode elevenlabs."
        )
    raise NotImplementedError(
        "ElevenLabs TTS call not yet implemented -- fill in once ELEVENLABS_API_KEY is confirmed working. "
        "Use --mode placeholder until then; downstream stages consume timing.json identically either way."
    )


def main():
    parser = argparse.ArgumentParser(description="Stage 5: generate voiceover + timing.json")
    parser.add_argument("--script-blocks", default="script_blocks.json")
    parser.add_argument("--audio-dir", default="public/audio")
    parser.add_argument("--output-wav", default="public/audio/full_narration.wav")
    parser.add_argument("--timing-output", default="timing.json")
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--mode", choices=["placeholder", "elevenlabs"], default="placeholder")
    args = parser.parse_args()

    if args.mode == "placeholder":
        timing = generate_placeholder_voiceover(
            args.script_blocks, args.audio_dir, args.output_wav, args.timing_output, args.fps
        )
        print(f"[placeholder mode] Wrote {args.output_wav} and {args.timing_output} "
              f"({timing['total_frames']} frames @ {timing['fps']}fps)")
    else:
        generate_elevenlabs_voiceover(args.script_blocks)


if __name__ == "__main__":
    main()
