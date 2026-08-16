"""Stage 1 — Frame Extraction.

Samples the source video at a fixed rate and separately detects hard
scene cuts, per remotion_translate_remake_spec.md Stage 1.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.common import ffmpeg_utils, io_utils


def run_stage1(input_path: str, frames_dir: str = "frames", fps: int = 1, scene_threshold: float = 0.4) -> dict:
    frame_paths = ffmpeg_utils.extract_frames(input_path, frames_dir, fps)
    scene_cuts = ffmpeg_utils.detect_scene_cuts(input_path, scene_threshold)
    io_utils.write_json(os.path.join(frames_dir, "scene_cuts.json"), scene_cuts)
    return {"frames": frame_paths, "scene_cuts": scene_cuts}


def main():
    parser = argparse.ArgumentParser(description="Stage 1: extract frames + scene cuts from the source video")
    parser.add_argument("--input", required=True, help="Path to source video")
    parser.add_argument("--frames-dir", default="frames")
    parser.add_argument("--fps", type=int, default=1)
    parser.add_argument("--scene-threshold", type=float, default=0.4)
    args = parser.parse_args()

    result = run_stage1(args.input, args.frames_dir, args.fps, args.scene_threshold)
    print(f"Wrote {len(result['frames'])} frames to {args.frames_dir}/")
    print(f"Detected {len(result['scene_cuts'])} scene cuts -> {args.frames_dir}/scene_cuts.json")
    print("Acceptance check (manual): confirm every distinct camera setup has a representative frame.")


if __name__ == "__main__":
    main()
