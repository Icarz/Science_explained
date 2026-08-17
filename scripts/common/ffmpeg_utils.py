# scripts/common/ffmpeg_utils.py
"""Thin subprocess wrappers around ffmpeg/ffprobe. No stage-specific logic here."""
import glob
import os
import re
import shutil
import subprocess
import tempfile


def run_ffmpeg(args: list[str]) -> subprocess.CompletedProcess:
    result = subprocess.run(args, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Command failed ({' '.join(args)}):\n{result.stderr}")
    return result


def extract_frames(input_path: str, output_dir: str, fps: int = 1) -> list[str]:
    os.makedirs(output_dir, exist_ok=True)
    # ffmpeg only overwrites frames up to the new video's length; higher-numbered
    # frames left over from a longer previous run would otherwise survive on disk
    # and be picked up by the glob below.
    for stale in glob.glob(os.path.join(output_dir, "frame_*.png")):
        os.remove(stale)
    pattern = os.path.join(output_dir, "frame_%03d.png")
    run_ffmpeg(["ffmpeg", "-y", "-i", input_path, "-vf", f"fps={fps}", pattern])
    return sorted(glob.glob(os.path.join(output_dir, "frame_*.png")))


def detect_scene_cuts(input_path: str, threshold: float = 0.4) -> list[dict]:
    args = [
        "ffmpeg", "-i", input_path,
        "-vf", f"select='gt(scene,{threshold})',showinfo",
        "-f", "null", "-",
    ]
    # scene-cut detection legitimately reports via stderr and a "no cuts found"
    # video still exits 0; only raise if ffmpeg itself errored out.
    result = subprocess.run(args, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Command failed ({' '.join(args)}):\n{result.stderr}")

    cuts = []
    frame_number = 0
    for line in result.stderr.splitlines():
        match = re.search(r"pts_time:([0-9.]+)", line)
        if match:
            frame_number += 1
            cuts.append({"timestamp_s": float(match.group(1)), "frame_number": frame_number})
    return cuts


def extract_audio(input_path: str, output_path: str) -> None:
    run_ffmpeg(["ffmpeg", "-y", "-i", input_path, "-vn", "-acodec", "pcm_s16le", "-ar", "44100", output_path])


def ffprobe_duration(path: str) -> float:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
        capture_output=True, text=True, check=True,
    )
    return float(result.stdout.strip())


def generate_silence(duration_s: float, output_path: str, sample_rate: int = 44100) -> None:
    run_ffmpeg([
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", f"anullsrc=r={sample_rate}:cl=mono",
        "-t", str(duration_s),
        output_path,
    ])


def concat_audio_with_gaps(
    block_paths: list[str],
    output_path: str,
    gap_s: float = 0.325,
    lead_in_s: float = 0.4,
    tail_s: float = 0.6,
) -> None:
    tmp_dir = tempfile.mkdtemp()
    try:
        inputs: list[str] = []

        lead_path = os.path.join(tmp_dir, "lead.wav")
        generate_silence(lead_in_s, lead_path)
        inputs.append(lead_path)

        for i, block_path in enumerate(block_paths):
            inputs.append(block_path)
            if i < len(block_paths) - 1:
                gap_path = os.path.join(tmp_dir, f"gap_{i}.wav")
                generate_silence(gap_s, gap_path)
                inputs.append(gap_path)

        tail_path = os.path.join(tmp_dir, "tail.wav")
        generate_silence(tail_s, tail_path)
        inputs.append(tail_path)

        args = ["ffmpeg", "-y"]
        for p in inputs:
            args += ["-i", p]
        n = len(inputs)
        filter_str = "".join(f"[{i}:a]" for i in range(n)) + f"concat=n={n}:v=0:a=1[out]"
        args += ["-filter_complex", filter_str, "-map", "[out]", output_path]
        run_ffmpeg(args)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
