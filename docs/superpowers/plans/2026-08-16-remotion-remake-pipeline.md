# Remotion Remake Pipeline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the runnable 9-stage pipeline scaffold (frame extraction → transcription → translation-budget check → segmentation → voiceover → visual-map validation → Remotion build → rights gate → render) described in the design doc, fully exercisable today with synthetic fixtures even though no source video or paid API keys exist yet.

**Architecture:** Python CLI scripts (stages 1–6, 8) built on three shared modules (`io_utils`, `timing_utils`, `ffmpeg_utils`), each stage importable as a function for testing and runnable as a script. Stage 8's gate is enforced from the Node/Remotion side (stages 7, 9) via an npm `prerender` lifecycle hook that shells out to a small Node script. Remotion project (`src/`) reads its scene list and timing from three generated (but git-tracked) JSON files, seeded with minimal placeholder content so the project type-checks and renders before real pipeline data exists.

**Tech Stack:** Python 3.12 (pytest, faster-whisper), ffmpeg (subprocess), Node 22 / npm, Remotion 4, TypeScript, React.

**Spec:** `docs/superpowers/specs/2026-08-16-remotion-remake-pipeline-design.md` (implementation design) and `remotion_translate_remake_spec.md` (original pipeline spec) — both at project root. Executors should read both; this plan argues from their decisions and doesn't restate every rationale.

## Global Constraints

- Composition: 1080×1920, 30fps (`remotion_translate_remake_spec.md` Stage 7).
- All animation via `useCurrentFrame()` / `interpolate()` / `spring()` / Remotion's seeded `random()` — never `Math.random()` or wall-clock time (determinism rule, Stage 7).
- Target total narration duration: 30–60s (Stage 4). Segmentation must error, not silently truncate, if out of range.
- Word-count timing budget: ≈2.5 words/sec; translated segments must land within ±15% of their target duration (Stage 3).
- Voiceover gaps: 0.3–0.35s between blocks, 0.4s lead-in, 0.6s tail (Stage 5). Use 0.325s as the concrete default gap.
- Stage 5 measures real clip duration via `ffprobe` after generation — never trusts the pre-computed target for timing math (Stage 5).
- Stage 8 is a **hard block**: `npm run render` must fail closed until `rights_gate.json` explicitly has `cleared: true`, set only via `scripts/stage8_rights_gate.py --clear "<note>"`.
- No ElevenLabs/Groq/OpenAI API key is configured on this machine. Stage 5 must default to `--placeholder` mode (silent clips of measured duration) and only require a key when `--elevenlabs` is explicitly requested.
- `faster-whisper` and `pytest` are not yet installed — added via `requirements.txt`, installed in Task 1.
- Static assets Remotion serves via `staticFile()` must live under `public/` (Remotion convention) — voiceover output path is `public/audio/full_narration.wav`, not `audio/full_narration.wav` at the project root. `.gitignore` must reflect this (`public/audio/`, not `audio/`).

---

## Task 1: Project config, shared IO utility, pytest scaffolding

**Files:**
- Create: `requirements.txt`
- Create: `config/pipeline.config.json`
- Create: `pyproject.toml`
- Create: `conftest.py`
- Create: `scripts/__init__.py`
- Create: `scripts/common/__init__.py`
- Create: `scripts/common/io_utils.py`
- Create: `tests/__init__.py`
- Create: `tests/common/__init__.py`
- Test: `tests/common/test_io_utils.py`
- Modify: `.gitignore` (fix `audio/` → `public/audio/`)

**Interfaces:**
- Produces: `io_utils.read_json(path: str | Path) -> Any`, `io_utils.write_json(path: str | Path, data: Any, indent: int = 2) -> None` — every later Python stage script imports these two functions.

- [ ] **Step 1: Write the failing test**

```python
# tests/common/test_io_utils.py
import json

from scripts.common import io_utils


def test_write_json_then_read_json_round_trips(tmp_path):
    path = tmp_path / "nested" / "data.json"
    payload = {"id": "block_00", "target_duration_s": 2.0, "elements": ["a", "b"]}

    io_utils.write_json(path, payload)
    result = io_utils.read_json(path)

    assert result == payload


def test_write_json_creates_parent_directories(tmp_path):
    path = tmp_path / "does" / "not" / "exist" / "out.json"

    io_utils.write_json(path, {"ok": True})

    assert path.exists()


def test_write_json_is_human_readable(tmp_path):
    path = tmp_path / "out.json"

    io_utils.write_json(path, {"a": 1})

    text = path.read_text()
    assert "\n" in text  # indented, not a single line
    assert json.loads(text) == {"a": 1}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/common/test_io_utils.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'scripts'` (package doesn't exist yet).

- [ ] **Step 3: Create the package scaffolding and pytest config**

```python
# scripts/__init__.py
```

```python
# scripts/common/__init__.py
```

```python
# tests/__init__.py
```

```python
# tests/common/__init__.py
```

```python
# conftest.py
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
```

```toml
# pyproject.toml
[tool.pytest.ini_options]
testpaths = ["tests"]
markers = [
    "slow: tests that download models or run heavier subprocess pipelines",
]
```

```text
# requirements.txt
faster-whisper>=1.0.0
pytest>=8.0.0
```

- [ ] **Step 4: Implement io_utils**

```python
# scripts/common/io_utils.py
"""Small JSON read/write helpers shared by every pipeline stage script."""
import json
from pathlib import Path
from typing import Any


def read_json(path: str | Path) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path: str | Path, data: Any, indent: int = 2) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=indent)
        f.write("\n")
```

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/common/test_io_utils.py -v`
Expected: PASS (3 tests)

- [ ] **Step 6: Add config file and fix .gitignore**

```json
// config/pipeline.config.json
{
  "source_video": "source.mp4",
  "language": "fr",
  "whisper_model": "medium",
  "extraction_fps": 1,
  "scene_threshold": 0.4,
  "video_fps": 30,
  "width": 1080,
  "height": 1920,
  "target_min_s": 30,
  "target_max_s": 60,
  "words_per_second": 2.5,
  "gap_s": 0.325,
  "lead_in_s": 0.4,
  "tail_s": 0.6
}
```

Update `.gitignore` (the `audio/` line was wrong per the Global Constraints note — Remotion's `staticFile()` requires assets under `public/`):

```text
node_modules/
frames/
public/audio/
out/
__pycache__/
*.pyc
.env
```

- [ ] **Step 7: Commit**

```bash
git add requirements.txt config/pipeline.config.json pyproject.toml conftest.py scripts/__init__.py scripts/common/__init__.py scripts/common/io_utils.py tests/__init__.py tests/common/__init__.py tests/common/test_io_utils.py .gitignore
git commit -m "feat: project scaffolding, config, and io_utils"
```

---

## Task 2: Timing utilities (word-count budget, frame math)

**Files:**
- Create: `scripts/common/timing_utils.py`
- Test: `tests/common/test_timing_utils.py`

**Interfaces:**
- Consumes: nothing new.
- Produces:
  - `timing_utils.seconds_to_frames(seconds: float, fps: int) -> int`
  - `timing_utils.estimate_duration_s(text: str, words_per_second: float = 2.5) -> float`
  - `timing_utils.validate_segment_budget(text: str, target_duration_s: float, words_per_second: float = 2.5, tolerance: float = 0.15) -> dict` — returns `{"estimated_duration_s": float, "target_duration_s": float, "delta_pct": float, "ok": bool}`
  - `timing_utils.compute_timing(block_order: list[str], block_durations_s: dict[str, float], fps: int, gap_s: float = 0.325, lead_in_s: float = 0.4, tail_s: float = 0.6) -> dict` — returns `{"frames": dict[str, int], "starts": dict[str, int], "total_frames": int, "fps": int}`. Used by Stage 5 and by the Remotion seed data in Task 12.

- [ ] **Step 1: Write the failing test**

```python
# tests/common/test_timing_utils.py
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/common/test_timing_utils.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'scripts.common.timing_utils'`

- [ ] **Step 3: Implement timing_utils**

```python
# scripts/common/timing_utils.py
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/common/test_timing_utils.py -v`
Expected: PASS (7 tests)

- [ ] **Step 5: Commit**

```bash
git add scripts/common/timing_utils.py tests/common/test_timing_utils.py
git commit -m "feat: timing_utils for frame math and translation budget checks"
```

---

## Task 3: ffmpeg wrapper utilities

**Files:**
- Create: `scripts/common/ffmpeg_utils.py`
- Test: `tests/common/test_ffmpeg_utils.py`

**Interfaces:**
- Consumes: nothing new (pure subprocess wrapping).
- Produces:
  - `ffmpeg_utils.run_ffmpeg(args: list[str]) -> subprocess.CompletedProcess` — raises `RuntimeError` on nonzero exit, stderr included in the message.
  - `ffmpeg_utils.extract_frames(input_path: str, output_dir: str, fps: int = 1) -> list[str]` — returns sorted list of written frame paths.
  - `ffmpeg_utils.detect_scene_cuts(input_path: str, threshold: float = 0.4) -> list[dict]` — each `{"timestamp_s": float, "frame_number": int}`.
  - `ffmpeg_utils.extract_audio(input_path: str, output_path: str) -> None`
  - `ffmpeg_utils.ffprobe_duration(path: str) -> float`
  - `ffmpeg_utils.generate_silence(duration_s: float, output_path: str, sample_rate: int = 44100) -> None`
  - `ffmpeg_utils.concat_audio_with_gaps(block_paths: list[str], output_path: str, gap_s: float = 0.325, lead_in_s: float = 0.4, tail_s: float = 0.6) -> None` — used by Stage 5.

- [ ] **Step 1: Write the failing test**

```python
# tests/common/test_ffmpeg_utils.py
import subprocess

import pytest

from scripts.common import ffmpeg_utils


def _make_test_video(path, duration_s=2):
    """2s synthetic video with a tone, for tests that need a real input file."""
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", f"testsrc=duration={duration_s}:size=320x240:rate=10",
            "-f", "lavfi", "-i", f"sine=frequency=440:duration={duration_s}",
            "-shortest", str(path),
        ],
        capture_output=True, check=True,
    )


def test_run_ffmpeg_raises_on_failure(tmp_path):
    with pytest.raises(RuntimeError):
        ffmpeg_utils.run_ffmpeg(["ffmpeg", "-y", "-i", str(tmp_path / "does_not_exist.mp4"), str(tmp_path / "out.mp4")])


def test_generate_silence_creates_file_with_correct_duration(tmp_path):
    out = tmp_path / "silence.wav"

    ffmpeg_utils.generate_silence(1.5, str(out))

    assert out.exists()
    duration = ffmpeg_utils.ffprobe_duration(str(out))
    assert duration == pytest.approx(1.5, abs=0.05)


def test_extract_frames_writes_expected_frame_count(tmp_path):
    video = tmp_path / "in.mp4"
    _make_test_video(video, duration_s=2)
    out_dir = tmp_path / "frames"

    frames = ffmpeg_utils.extract_frames(str(video), str(out_dir), fps=1)

    assert len(frames) == 2  # 2s at 1fps
    assert all(p.endswith(".png") for p in frames)
    assert (out_dir / "frame_001.png").exists()


def test_extract_audio_produces_wav(tmp_path):
    video = tmp_path / "in.mp4"
    _make_test_video(video, duration_s=1)
    out_wav = tmp_path / "audio.wav"

    ffmpeg_utils.extract_audio(str(video), str(out_wav))

    assert out_wav.exists()
    assert ffmpeg_utils.ffprobe_duration(str(out_wav)) == pytest.approx(1.0, abs=0.1)


def test_concat_audio_with_gaps_sums_durations(tmp_path):
    block_a = tmp_path / "a.wav"
    block_b = tmp_path / "b.wav"
    ffmpeg_utils.generate_silence(1.0, str(block_a))
    ffmpeg_utils.generate_silence(1.0, str(block_b))
    out = tmp_path / "full.wav"

    ffmpeg_utils.concat_audio_with_gaps(
        [str(block_a), str(block_b)], str(out), gap_s=0.325, lead_in_s=0.4, tail_s=0.6
    )

    expected = 0.4 + 1.0 + 0.325 + 1.0 + 0.6
    assert ffmpeg_utils.ffprobe_duration(str(out)) == pytest.approx(expected, abs=0.05)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/common/test_ffmpeg_utils.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'scripts.common.ffmpeg_utils'`

- [ ] **Step 3: Implement ffmpeg_utils**

```python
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/common/test_ffmpeg_utils.py -v`
Expected: PASS (5 tests)

- [ ] **Step 5: Commit**

```bash
git add scripts/common/ffmpeg_utils.py tests/common/test_ffmpeg_utils.py
git commit -m "feat: ffmpeg_utils wrapping frame/audio extraction and silence generation"
```

---

## Task 4: Stage 1 — frame extraction script

**Files:**
- Create: `scripts/stage1_extract_frames.py`
- Test: `tests/test_stage1_extract_frames.py`

**Interfaces:**
- Consumes: `ffmpeg_utils.extract_frames`, `ffmpeg_utils.detect_scene_cuts`, `io_utils.write_json`.
- Produces: `stage1_extract_frames.run_stage1(input_path: str, frames_dir: str = "frames", fps: int = 1, scene_threshold: float = 0.4) -> dict` — returns `{"frames": list[str], "scene_cuts": list[dict]}`. Writes `<frames_dir>/scene_cuts.json`. CLI: `python scripts/stage1_extract_frames.py --input <video> [--frames-dir frames] [--fps 1] [--scene-threshold 0.4]`.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_stage1_extract_frames.py
import subprocess

from scripts import stage1_extract_frames
from scripts.common import io_utils


def _make_test_video(path, duration_s=3):
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", f"testsrc=duration={duration_s}:size=320x240:rate=10",
            str(path),
        ],
        capture_output=True, check=True,
    )


def test_run_stage1_writes_frames_and_scene_cuts_json(tmp_path):
    video = tmp_path / "in.mp4"
    _make_test_video(video, duration_s=3)
    frames_dir = tmp_path / "frames"

    result = stage1_extract_frames.run_stage1(str(video), frames_dir=str(frames_dir), fps=1)

    assert len(result["frames"]) == 3
    scene_cuts_path = frames_dir / "scene_cuts.json"
    assert scene_cuts_path.exists()
    on_disk = io_utils.read_json(scene_cuts_path)
    assert on_disk == result["scene_cuts"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_stage1_extract_frames.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'scripts.stage1_extract_frames'`

- [ ] **Step 3: Implement stage1**

```python
# scripts/stage1_extract_frames.py
"""Stage 1 — Frame Extraction.

Samples the source video at a fixed rate and separately detects hard
scene cuts, per remotion_translate_remake_spec.md Stage 1.
"""
import argparse
import os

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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_stage1_extract_frames.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add scripts/stage1_extract_frames.py tests/test_stage1_extract_frames.py
git commit -m "feat: stage 1 frame extraction script"
```

---

## Task 5: Stage 2 — transcription script

**Files:**
- Create: `scripts/stage2_transcribe.py`
- Test: `tests/test_stage2_transcribe.py`

**Interfaces:**
- Consumes: `ffmpeg_utils.extract_audio`, `io_utils.write_json`, `faster_whisper.WhisperModel`.
- Produces: `stage2_transcribe.run_stage2(input_path: str, audio_path: str = "audio.wav", output_path: str = "transcript_fr.json", model_size: str = "medium", language: str = "fr") -> list[dict]` — each item `{"start_s": float, "end_s": float, "text": str}`. CLI: `python scripts/stage2_transcribe.py --input <video> [--model medium] [--language fr]`.

This stage needs network access the first time (faster-whisper downloads model weights) and is slow — its test is marked `slow` and uses the smallest model on a 1-second clip.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_stage2_transcribe.py
import subprocess

import pytest

from scripts import stage2_transcribe


def _make_test_video(path, duration_s=1):
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", f"testsrc=duration={duration_s}:size=320x240:rate=10",
            "-f", "lavfi", "-i", f"sine=frequency=440:duration={duration_s}",
            "-shortest", str(path),
        ],
        capture_output=True, check=True,
    )


@pytest.mark.slow
def test_run_stage2_produces_well_shaped_transcript(tmp_path):
    video = tmp_path / "in.mp4"
    _make_test_video(video, duration_s=1)
    audio_path = tmp_path / "audio.wav"
    output_path = tmp_path / "transcript_fr.json"

    # tiny model + a 1s tone (not real speech): asserting on *structure*,
    # not transcribed content, since there's no real speech to transcribe.
    result = stage2_transcribe.run_stage2(
        str(video), audio_path=str(audio_path), output_path=str(output_path), model_size="tiny"
    )

    assert isinstance(result, list)
    assert audio_path.exists()
    assert output_path.exists()
    for segment in result:
        assert set(segment.keys()) == {"start_s", "end_s", "text"}
        assert isinstance(segment["start_s"], float)
        assert isinstance(segment["end_s"], float)
        assert isinstance(segment["text"], str)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_stage2_transcribe.py -v -m slow`
Expected: FAIL — `ModuleNotFoundError: No module named 'scripts.stage2_transcribe'`

- [ ] **Step 3: Install faster-whisper and implement stage2**

Run: `pip install -r requirements.txt`

```python
# scripts/stage2_transcribe.py
"""Stage 2 — Audio Extraction & Transcription.

Extracts audio, runs local faster-whisper, writes transcript_fr.json.
Cross-validating against burned-in captions (Stage 2's acceptance
criterion) is a manual step against Stage 1's frames/ output -- not
automatable here.
"""
import argparse

from scripts.common import ffmpeg_utils, io_utils


def run_stage2(
    input_path: str,
    audio_path: str = "audio.wav",
    output_path: str = "transcript_fr.json",
    model_size: str = "medium",
    language: str = "fr",
) -> list[dict]:
    from faster_whisper import WhisperModel

    ffmpeg_utils.extract_audio(input_path, audio_path)

    model = WhisperModel(model_size)
    segments, _info = model.transcribe(audio_path, language=language)

    result = [
        {"start_s": float(seg.start), "end_s": float(seg.end), "text": seg.text.strip()}
        for seg in segments
    ]
    io_utils.write_json(output_path, result)
    return result


def main():
    parser = argparse.ArgumentParser(description="Stage 2: transcribe source audio (French)")
    parser.add_argument("--input", required=True, help="Path to source video")
    parser.add_argument("--audio-path", default="audio.wav")
    parser.add_argument("--output", default="transcript_fr.json")
    parser.add_argument("--model", default="medium")
    parser.add_argument("--language", default="fr")
    args = parser.parse_args()

    result = run_stage2(args.input, args.audio_path, args.output, args.model, args.language)
    print(f"Wrote {len(result)} segments to {args.output}")
    print("Acceptance check (manual): diff each segment's text against the burned-in captions "
          "visible in frames/ -- burned captions win on disagreement.")


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_stage2_transcribe.py -v -m slow`
Expected: PASS (downloads the `tiny` model on first run; requires network)

- [ ] **Step 5: Commit**

```bash
git add scripts/stage2_transcribe.py tests/test_stage2_transcribe.py requirements.txt
git commit -m "feat: stage 2 local transcription via faster-whisper"
```

---

## Task 6: Stage 3 — translation budget helper

**Files:**
- Create: `scripts/stage3_translate_helper.py`
- Test: `tests/test_stage3_translate_helper.py`

**Note:** the FR→EN translation pass itself is done by Claude directly in conversation when the pipeline reaches this stage (per the design doc) — this script only validates a hand-written `transcript_en.json` against the timing budget.

**Interfaces:**
- Consumes: `timing_utils.validate_segment_budget`, `io_utils.read_json`.
- Produces: `stage3_translate_helper.check_translation_budget(transcript_en_path: str, words_per_second: float = 2.5, tolerance: float = 0.15) -> dict` — returns `{"all_ok": bool, "segments": list[dict]}`, each segment result extended with `start_s`. CLI: `python scripts/stage3_translate_helper.py --transcript transcript_en.json`, exits 1 if `all_ok` is `False`.
- `transcript_en.json` shape consumed: `list[{"start_s": float, "end_s": float, "text": str, "target_duration_s": float}]`.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_stage3_translate_helper.py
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_stage3_translate_helper.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'scripts.stage3_translate_helper'`

- [ ] **Step 3: Implement stage3 helper**

```python
# scripts/stage3_translate_helper.py
"""Stage 3 — Translation budget check.

The translation itself is a Claude-in-the-loop step (naturalness,
technical-term preservation, idiom flags -- see
remotion_translate_remake_spec.md Stage 3). This script only validates
the resulting transcript_en.json against the per-segment word-count
timing budget.
"""
import argparse
import sys

from scripts.common import io_utils, timing_utils


def check_translation_budget(
    transcript_en_path: str, words_per_second: float = 2.5, tolerance: float = 0.15
) -> dict:
    segments = io_utils.read_json(transcript_en_path)
    results = []
    all_ok = True

    for segment in segments:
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_stage3_translate_helper.py -v`
Expected: PASS (2 tests)

- [ ] **Step 5: Commit**

```bash
git add scripts/stage3_translate_helper.py tests/test_stage3_translate_helper.py
git commit -m "feat: stage 3 translation timing-budget validator"
```

---

## Task 7: Stage 4 — script segmentation

**Files:**
- Create: `scripts/stage4_segment_script.py`
- Test: `tests/test_stage4_segment_script.py`

**Interfaces:**
- Consumes: `io_utils.read_json`, `io_utils.write_json`.
- Produces: `stage4_segment_script.segment_script(transcript_en_path: str, scene_cuts_path: str, output_path: str = "script_blocks.json", target_min_s: float = 30, target_max_s: float = 60) -> list[dict]` — each block `{"id": str, "text_en": str, "visual_ref_frame": str, "target_duration_s": float}`, `id` formatted `block_00`, `block_01`, ... and `visual_ref_frame` formatted `frame_NNN` matching Stage 1's `frame_%03d.png` naming. Raises `ValueError` if segment counts mismatch or total duration is outside `[target_min_s, target_max_s]`. CLI: `python scripts/stage4_segment_script.py --transcript transcript_en.json --scene-cuts frames/scene_cuts.json`.

- [ ] **Step 1: Write the failing test**

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_stage4_segment_script.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'scripts.stage4_segment_script'`

- [ ] **Step 3: Implement stage4**

```python
# scripts/stage4_segment_script.py
"""Stage 4 — Script Segmentation.

One transcript segment = one scene cut = one Remotion Sequence.
Enforces the 30-60s Shorts duration target by refusing to proceed
(rather than silently compressing narration speed) if out of range.
"""
import argparse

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
        raise ValueError(
            f"Segment count mismatch: {len(transcript)} transcript segments vs {len(cuts)} scene cuts. "
            "Segments must map 1:1 -- re-run Stage 1/Stage 2/Stage 3 until they align."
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_stage4_segment_script.py -v`
Expected: PASS (3 tests)

- [ ] **Step 5: Commit**

```bash
git add scripts/stage4_segment_script.py tests/test_stage4_segment_script.py
git commit -m "feat: stage 4 script segmentation with duration-range enforcement"
```

---

## Task 8: Stage 5 — placeholder voiceover generation

**Files:**
- Create: `scripts/stage5_generate_voiceover.py`
- Test: `tests/test_stage5_generate_voiceover.py`

**Interfaces:**
- Consumes: `ffmpeg_utils.generate_silence`, `ffmpeg_utils.ffprobe_duration`, `ffmpeg_utils.concat_audio_with_gaps`, `timing_utils.compute_timing`, `io_utils.read_json`, `io_utils.write_json`.
- Produces: `stage5_generate_voiceover.generate_placeholder_voiceover(script_blocks_path: str, audio_dir: str = "public/audio", output_wav: str = "public/audio/full_narration.wav", timing_path: str = "timing.json", fps: int = 30, gap_s: float = 0.325, lead_in_s: float = 0.4, tail_s: float = 0.6) -> dict` — returns the `timing.json` dict. Writes one `<audio_dir>/<block_id>.wav` per block plus `output_wav` and `timing_path`. CLI: `python scripts/stage5_generate_voiceover.py --script-blocks script_blocks.json --mode placeholder`. `--mode elevenlabs` is accepted by the CLI but exits with a clear setup message if `ELEVENLABS_API_KEY` is unset (real ElevenLabs call is out of scope for this plan — ships as a stub raising `NotImplementedError` with the setup message, to be filled in once a key exists).

- [ ] **Step 1: Write the failing test**

```python
# tests/test_stage5_generate_voiceover.py
import pytest

from scripts import stage5_generate_voiceover
from scripts.common import ffmpeg_utils, io_utils


def test_generate_placeholder_voiceover_writes_full_narration_and_timing(tmp_path):
    blocks = [
        {"id": "block_00", "text_en": "hello", "visual_ref_frame": "frame_001", "target_duration_s": 1.0},
        {"id": "block_01", "text_en": "world", "visual_ref_frame": "frame_002", "target_duration_s": 1.0},
    ]
    script_blocks_path = tmp_path / "script_blocks.json"
    io_utils.write_json(script_blocks_path, blocks)

    audio_dir = tmp_path / "public" / "audio"
    output_wav = audio_dir / "full_narration.wav"
    timing_path = tmp_path / "timing.json"

    timing = stage5_generate_voiceover.generate_placeholder_voiceover(
        str(script_blocks_path),
        audio_dir=str(audio_dir),
        output_wav=str(output_wav),
        timing_path=str(timing_path),
        fps=30,
    )

    assert (audio_dir / "block_00.wav").exists()
    assert (audio_dir / "block_01.wav").exists()
    assert output_wav.exists()
    assert timing_path.exists()
    assert timing["fps"] == 30
    assert set(timing["frames"].keys()) == {"block_00", "block_01"}
    assert timing == io_utils.read_json(timing_path)

    expected_total_s = 0.4 + 1.0 + 0.325 + 1.0 + 0.6
    assert ffmpeg_utils.ffprobe_duration(str(output_wav)) == pytest.approx(expected_total_s, abs=0.05)


def test_elevenlabs_mode_without_api_key_raises_clear_error(tmp_path, monkeypatch):
    monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)
    blocks_path = tmp_path / "script_blocks.json"
    io_utils.write_json(blocks_path, [
        {"id": "block_00", "text_en": "hi", "visual_ref_frame": "frame_001", "target_duration_s": 1.0}
    ])

    with pytest.raises(RuntimeError, match="ELEVENLABS_API_KEY"):
        stage5_generate_voiceover.generate_elevenlabs_voiceover(str(blocks_path))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_stage5_generate_voiceover.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'scripts.stage5_generate_voiceover'`

- [ ] **Step 3: Implement stage5**

```python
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_stage5_generate_voiceover.py -v`
Expected: PASS (2 tests)

- [ ] **Step 5: Commit**

```bash
git add scripts/stage5_generate_voiceover.py tests/test_stage5_generate_voiceover.py
git commit -m "feat: stage 5 placeholder voiceover + timing.json generation"
```

---

## Task 9: Stage 6 — visual map schema validator

**Files:**
- Create: `scripts/stage6_visual_map_helper.py`
- Test: `tests/test_stage6_visual_map_helper.py`

**Note:** `visual_map.json` content itself is hand-authored (a design judgment call — what each shot looks like as flat 2D, informed by looking at Stage 1's frames). This script validates structure/coverage only.

**Interfaces:**
- Consumes: `io_utils.read_json`.
- Produces: `stage6_visual_map_helper.validate_visual_map(visual_map_path: str, script_blocks_path: str) -> dict` — returns `{"ok": bool, "errors": list[str]}`. Expected `visual_map.json` shape: `list[{"block_id": str, "frame_ref": str, "subject": str, "composition_notes": str, "elements": list[str]}]`, one entry per `script_blocks.json` block id.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_stage6_visual_map_helper.py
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


def test_validate_visual_map_flags_missing_keys(tmp_path):
    blocks_path = _write_blocks(tmp_path, ["block_00"])
    visual_map_path = tmp_path / "visual_map.json"
    io_utils.write_json(visual_map_path, [{"block_id": "block_00", "frame_ref": "frame_001"}])

    report = stage6_visual_map_helper.validate_visual_map(str(visual_map_path), str(blocks_path))

    assert report["ok"] is False
    assert any("subject" in e for e in report["errors"])
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_stage6_visual_map_helper.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'scripts.stage6_visual_map_helper'`

- [ ] **Step 3: Implement stage6 helper**

```python
# scripts/stage6_visual_map_helper.py
"""Stage 6 — Visual map schema validator.

visual_map.json content is a hand-authored design decision (per-shot
flat-2D composition notes); this only checks it's complete and well-formed.
"""
import argparse

from scripts.common import io_utils

REQUIRED_KEYS = {"block_id", "frame_ref", "subject", "composition_notes", "elements"}


def validate_visual_map(visual_map_path: str, script_blocks_path: str) -> dict:
    visual_map = io_utils.read_json(visual_map_path)
    blocks = io_utils.read_json(script_blocks_path)

    block_ids = {b["id"] for b in blocks}
    entries_by_id = {e.get("block_id"): e for e in visual_map}
    errors = []

    missing = block_ids - entries_by_id.keys()
    extra = entries_by_id.keys() - block_ids
    if missing:
        errors.append(f"Missing visual mapping for blocks: {sorted(missing)}")
    if extra:
        errors.append(f"visual_map.json references unknown block ids: {sorted(extra)}")

    for entry in visual_map:
        missing_keys = REQUIRED_KEYS - entry.keys()
        if missing_keys:
            errors.append(f"Entry {entry.get('block_id', '?')} missing keys: {sorted(missing_keys)}")

    return {"ok": len(errors) == 0, "errors": errors}


def main():
    parser = argparse.ArgumentParser(description="Stage 6: validate visual_map.json against script_blocks.json")
    parser.add_argument("--visual-map", default="visual_map.json")
    parser.add_argument("--script-blocks", default="script_blocks.json")
    args = parser.parse_args()

    report = validate_visual_map(args.visual_map, args.script_blocks)
    if report["ok"]:
        print("visual_map.json is valid and covers every block.")
    else:
        for err in report["errors"]:
            print(f"ERROR: {err}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_stage6_visual_map_helper.py -v`
Expected: PASS (3 tests)

- [ ] **Step 5: Commit**

```bash
git add scripts/stage6_visual_map_helper.py tests/test_stage6_visual_map_helper.py
git commit -m "feat: stage 6 visual_map.json schema validator"
```

---

## Task 10: Stage 8 — rights gate script

**Files:**
- Create: `scripts/stage8_rights_gate.py`
- Test: `tests/test_stage8_rights_gate.py`

**Interfaces:**
- Consumes: `io_utils.read_json`, `io_utils.write_json`.
- Produces: `stage8_rights_gate.read_gate(path: str = "rights_gate.json") -> dict` (returns `{"cleared": False, "note": None, "timestamp": None}` if the file doesn't exist yet); `stage8_rights_gate.clear_gate(note: str, path: str = "rights_gate.json") -> dict` — raises `ValueError` if `note` is empty/whitespace, otherwise writes and returns `{"cleared": True, "note": str, "timestamp": <ISO8601 str>}`. This is the file Task 11's `checkRightsGate.js` reads.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_stage8_rights_gate.py
import pytest

from scripts import stage8_rights_gate


def test_read_gate_defaults_to_not_cleared_when_file_missing(tmp_path):
    gate = stage8_rights_gate.read_gate(str(tmp_path / "rights_gate.json"))
    assert gate == {"cleared": False, "note": None, "timestamp": None}


def test_clear_gate_requires_a_note(tmp_path):
    with pytest.raises(ValueError):
        stage8_rights_gate.clear_gate("   ", str(tmp_path / "rights_gate.json"))


def test_clear_gate_writes_cleared_true_with_note_and_timestamp(tmp_path):
    path = tmp_path / "rights_gate.json"

    result = stage8_rights_gate.clear_gate("Internal reference only, not publishing.", str(path))

    assert result["cleared"] is True
    assert result["note"] == "Internal reference only, not publishing."
    assert result["timestamp"]  # non-empty ISO timestamp
    assert stage8_rights_gate.read_gate(str(path)) == result
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_stage8_rights_gate.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'scripts.stage8_rights_gate'`

- [ ] **Step 3: Implement stage8**

```python
# scripts/stage8_rights_gate.py
"""Stage 8 — Rights/Compliance Gate.

Not a technical check -- a recorded human decision. rights_gate.json
is read by scripts/checkRightsGate.js, which npm's "prerender" hook
runs automatically before `npm run render`.
"""
import argparse
import os
from datetime import datetime, timezone

from scripts.common import io_utils


def read_gate(path: str = "rights_gate.json") -> dict:
    if not os.path.exists(path):
        return {"cleared": False, "note": None, "timestamp": None}
    return io_utils.read_json(path)


def clear_gate(note: str, path: str = "rights_gate.json") -> dict:
    if not note or not note.strip():
        raise ValueError("A note explaining the rights decision is required to clear the gate.")

    data = {
        "cleared": True,
        "note": note,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    io_utils.write_json(path, data)
    return data


def main():
    parser = argparse.ArgumentParser(description="Stage 8: rights/compliance gate")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--status", action="store_true", help="Print current gate state")
    group.add_argument("--clear", metavar="NOTE", help="Clear the gate with a note explaining the decision")
    parser.add_argument("--path", default="rights_gate.json")
    args = parser.parse_args()

    if args.status:
        gate = read_gate(args.path)
        print(gate)
    else:
        result = clear_gate(args.clear, args.path)
        print(f"Rights gate cleared at {result['timestamp']}.")
        print(f"Note: {result['note']}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_stage8_rights_gate.py -v`
Expected: PASS (3 tests)

- [ ] **Step 5: Commit**

```bash
git add scripts/stage8_rights_gate.py tests/test_stage8_rights_gate.py
git commit -m "feat: stage 8 rights gate read/clear script"
```

---

## Task 11: Node-side rights gate check

**Files:**
- Create: `scripts/checkRightsGate.js`

**Interfaces:**
- Consumes: `rights_gate.json` at the project root (written by Task 10's `stage8_rights_gate.clear_gate`).
- Produces: exits `0` and prints a confirmation if `cleared === true`; exits `1` with a setup message otherwise. Wired into `package.json`'s `"prerender"` script in Task 12 so `npm run render` cannot proceed without it.

Since this is a tiny, dependency-free Node script wrapping file I/O, its test is a direct behavioral check rather than a test-framework suite (matches the plan template's "Run: / Expected:" step form).

- [ ] **Step 1: Verify current (pre-implementation) behavior is absent**

Run: `node scripts/checkRightsGate.js`
Expected: FAIL — `Error: Cannot find module '.../scripts/checkRightsGate.js'`

- [ ] **Step 2: Implement checkRightsGate.js**

```js
// scripts/checkRightsGate.js
const fs = require("fs");
const path = require("path");

const gatePath = path.join(__dirname, "..", "rights_gate.json");

function main() {
  if (!fs.existsSync(gatePath)) {
    console.error(
      'Rights gate not cleared. Run: python scripts/stage8_rights_gate.py --clear "<reason>"'
    );
    process.exit(1);
  }

  const gate = JSON.parse(fs.readFileSync(gatePath, "utf-8"));
  if (gate.cleared !== true) {
    console.error(
      'Rights gate not cleared. Run: python scripts/stage8_rights_gate.py --clear "<reason>"'
    );
    process.exit(1);
  }

  console.log(`Rights gate cleared at ${gate.timestamp}: ${gate.note}`);
  process.exit(0);
}

main();
```

- [ ] **Step 3: Verify it blocks when the gate hasn't been cleared**

Run (from a directory with no `rights_gate.json`): `node scripts/checkRightsGate.js; echo "exit code: $?"`
Expected: prints the "Rights gate not cleared" message to stderr, `exit code: 1`

- [ ] **Step 4: Verify it passes once cleared**

Run:
```bash
python scripts/stage8_rights_gate.py --clear "Test clearance for pipeline scaffolding verification."
node scripts/checkRightsGate.js; echo "exit code: $?"
```
Expected: prints `Rights gate cleared at <timestamp>: Test clearance for pipeline scaffolding verification.`, `exit code: 0`

Then clean up the test artifact so the real gate stays unset for actual use:
Run: `rm rights_gate.json`

- [ ] **Step 5: Commit**

```bash
git add scripts/checkRightsGate.js
git commit -m "feat: node-side rights gate check for the prerender hook"
```

---

## Task 12: Remotion project base (config, entrypoint, minimal composition, seed data)

**Files:**
- Create: `package.json`
- Create: `tsconfig.json`
- Create: `src/index.ts`
- Create: `src/Root.tsx`
- Create: `src/Remake.tsx` (minimal placeholder — expanded in Task 13)
- Create: `timing.json` (seed)
- Create: `script_blocks.json` (seed)
- Create: `visual_map.json` (seed)

**Interfaces:**
- Produces: a registered Remotion composition named `"Remake"`, 1080×1920, fps/duration driven by `timing.json`'s `fps`/`total_frames`. `src/Remake.tsx` exports `Remake: React.FC` — Task 13 expands its internals but keeps this export signature, since `Root.tsx` imports it by name.
- Seed data establishes the JSON shapes every later real pipeline run overwrites: `script_blocks.json: list[{id, text_en, visual_ref_frame, target_duration_s}]`, `visual_map.json: list[{block_id, frame_ref, subject, composition_notes, elements}]`, `timing.json: {frames, starts, total_frames, fps}` (same shape as Task 8's `compute_timing` output).

- [ ] **Step 1: Write package.json and tsconfig.json**

```json
// package.json
{
  "name": "science-explained-remake-pipeline",
  "version": "0.1.0",
  "private": true,
  "scripts": {
    "prerender": "node scripts/checkRightsGate.js",
    "render": "remotion render src/index.ts Remake out/final.mp4",
    "preview": "remotion studio"
  },
  "dependencies": {
    "@remotion/cli": "^4.0.0",
    "react": "^18.3.1",
    "react-dom": "^18.3.1",
    "remotion": "^4.0.0"
  },
  "devDependencies": {
    "@types/react": "^18.3.0",
    "@types/react-dom": "^18.3.0",
    "typescript": "^5.5.0"
  }
}
```

```json
// tsconfig.json
{
  "compilerOptions": {
    "target": "ES2018",
    "module": "ESNext",
    "moduleResolution": "bundler",
    "jsx": "react-jsx",
    "esModuleInterop": true,
    "resolveJsonModule": true,
    "strict": true,
    "skipLibCheck": true,
    "noEmit": true
  },
  "include": ["src", "*.json"]
}
```

- [ ] **Step 2: Install dependencies**

Run: `npm install`
Expected: `node_modules/` populated, no errors.

- [ ] **Step 3: Write seed data files**

```json
// script_blocks.json (seed — overwritten by Stage 4)
[
  {
    "id": "block_00",
    "text_en": "Placeholder caption.",
    "visual_ref_frame": "frame_001",
    "target_duration_s": 2.0
  }
]
```

```json
// visual_map.json (seed — overwritten by Stage 6)
[
  {
    "block_id": "block_00",
    "frame_ref": "frame_001",
    "subject": "placeholder",
    "composition_notes": "seed fixture, replace with real Stage 6 mapping",
    "elements": ["background", "wireframe-shape", "caption"]
  }
]
```

```json
// timing.json (seed — overwritten by Stage 5; matches compute_timing(["block_00"], {"block_00": 2.0}, fps=30))
{
  "frames": { "block_00": 60 },
  "starts": { "block_00": 12 },
  "total_frames": 90,
  "fps": 30
}
```

- [ ] **Step 4: Write the entrypoint, Root, and a minimal Remake placeholder**

```ts
// src/index.ts
import { registerRoot } from "remotion";
import { Root } from "./Root";

registerRoot(Root);
```

```tsx
// src/Root.tsx
import React from "react";
import { Composition } from "remotion";
import { Remake } from "./Remake";
import timing from "../timing.json";

export const Root: React.FC = () => {
  return (
    <Composition
      id="Remake"
      component={Remake}
      durationInFrames={timing.total_frames}
      fps={timing.fps}
      width={1080}
      height={1920}
    />
  );
};
```

```tsx
// src/Remake.tsx
// Minimal placeholder -- expanded in Task 13 with Sequences, components, and Audio.
import React from "react";
import { AbsoluteFill } from "remotion";

export const Remake: React.FC = () => {
  return <AbsoluteFill style={{ backgroundColor: "#050b18" }} />;
};
```

- [ ] **Step 5: Run the type-check test**

Run: `npx tsc --noEmit`
Expected: no output, exit code 0.

- [ ] **Step 6: Run the render smoke test**

Run: `npx remotion render src/index.ts Remake out/smoke.mp4 --frames=0-0`
Expected: completes without error, `out/smoke.mp4` exists (single-frame render of the dark-navy background).

- [ ] **Step 7: Commit**

```bash
git add package.json package-lock.json tsconfig.json src/index.ts src/Root.tsx src/Remake.tsx script_blocks.json visual_map.json timing.json
git commit -m "feat: Remotion project base with seed pipeline data"
```

---

## Task 13: Remotion visual components and full Remake composition

**Files:**
- Create: `src/components/Starfield.tsx`
- Create: `src/components/WireframeShape.tsx`
- Create: `src/components/AccentFlow.tsx`
- Create: `src/components/Captions.tsx`
- Modify: `src/Remake.tsx` (replace placeholder with full composition)

**Interfaces:**
- Consumes: `timing.json`, `script_blocks.json`, `visual_map.json` (all seeded in Task 12); `staticFile("audio/full_narration.wav")` resolving to `public/audio/full_narration.wav`.
- Produces: `Starfield: React.FC` (no props), `WireframeShape: React.FC<{ blockId: string }>`, `AccentFlow: React.FC<{ blockId: string }>`, `Captions: React.FC<{ text: string }>` — all consumed by the expanded `Remake.tsx`.

- [ ] **Step 1: Implement the design-token components**

```tsx
// src/components/Starfield.tsx
// Dark navy background, animated star-dot field, slow parallax drift.
// Uses Remotion's seeded random() (deterministic per the render-determinism
// rule), never Math.random().
import React from "react";
import { AbsoluteFill, random, useCurrentFrame } from "remotion";

const STAR_COUNT = 80;

export const Starfield: React.FC = () => {
  const frame = useCurrentFrame();

  const stars = new Array(STAR_COUNT).fill(0).map((_, i) => {
    const seedX = random(`star-x-${i}`);
    const seedY = random(`star-y-${i}`);
    const speed = 0.02 + random(`star-speed-${i}`) * 0.03;
    const y = (seedY * 100 + frame * speed) % 100;
    return { x: seedX * 100, y };
  });

  return (
    <AbsoluteFill style={{ backgroundColor: "#050b18" }}>
      <svg width="100%" height="100%" style={{ position: "absolute" }}>
        {stars.map((s, i) => (
          <circle key={i} cx={`${s.x}%`} cy={`${s.y}%`} r={1.2} fill="#ffffff" opacity={0.6} />
        ))}
      </svg>
    </AbsoluteFill>
  );
};
```

```tsx
// src/components/WireframeShape.tsx
// Glowing cyan-blue SVG stroke with a stroke-dasharray draw-on reveal.
// The actual per-shot geometry is a Stage 6 design decision (visual_map.json);
// this renders a generic placeholder line until real per-block paths are
// authored -- swap the `d` attribute per block_id when doing that pass.
import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";

const DASH_LENGTH = 1000;

export const WireframeShape: React.FC<{ blockId: string }> = ({ blockId }) => {
  const frame = useCurrentFrame();
  const progress = interpolate(frame, [0, 20], [0, 1], { extrapolateRight: "clamp" });

  return (
    <AbsoluteFill>
      <svg width="100%" height="100%" viewBox="0 0 1080 1920">
        <defs>
          <filter id={`glow-${blockId}`}>
            <feGaussianBlur stdDeviation="4" result="blur" />
          </filter>
        </defs>
        <path
          d="M 200 900 L 880 900"
          stroke="#4fc3f7"
          strokeWidth={4}
          fill="none"
          opacity={0.6}
          filter={`url(#glow-${blockId})`}
          strokeDasharray={DASH_LENGTH}
          strokeDashoffset={DASH_LENGTH * (1 - progress)}
        />
        <path
          d="M 200 900 L 880 900"
          stroke="#4fc3f7"
          strokeWidth={1.5}
          fill="none"
          strokeDasharray={DASH_LENGTH}
          strokeDashoffset={DASH_LENGTH * (1 - progress)}
        />
      </svg>
    </AbsoluteFill>
  );
};
```

```tsx
// src/components/AccentFlow.tsx
// Hot red accent for energy/force-flow elements only -- never structural lines.
import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";

const DASH_LENGTH = 600;

export const AccentFlow: React.FC<{ blockId: string }> = ({ blockId }) => {
  const frame = useCurrentFrame();
  const progress = interpolate(frame, [10, 30], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <AbsoluteFill>
      <svg width="100%" height="100%" viewBox="0 0 1080 1920">
        <path
          d="M 340 960 L 740 960"
          stroke="#ff3b30"
          strokeWidth={2}
          fill="none"
          strokeDasharray={DASH_LENGTH}
          strokeDashoffset={DASH_LENGTH * (1 - progress)}
          data-block={blockId}
        />
      </svg>
    </AbsoluteFill>
  );
};
```

```tsx
// src/components/Captions.tsx
// Bold sans-serif caption, bottom-third safe zone, dark semi-opaque pill.
import React from "react";
import { AbsoluteFill } from "remotion";

export const Captions: React.FC<{ text: string }> = ({ text }) => {
  return (
    <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 160 }}>
      <div
        style={{
          backgroundColor: "rgba(5, 11, 24, 0.75)",
          borderRadius: 24,
          padding: "16px 32px",
          maxWidth: "85%",
        }}
      >
        <span
          style={{
            fontFamily: "Inter, sans-serif",
            fontWeight: 700,
            fontSize: 44,
            color: "#ffffff",
            textAlign: "center",
          }}
        >
          {text}
        </span>
      </div>
    </AbsoluteFill>
  );
};
```

- [ ] **Step 2: Expand Remake.tsx to the full composition**

```tsx
// src/Remake.tsx
import React from "react";
import { AbsoluteFill, Audio, Sequence, staticFile } from "remotion";
import timing from "../timing.json";
import scriptBlocks from "../script_blocks.json";
import { Starfield } from "./components/Starfield";
import { WireframeShape } from "./components/WireframeShape";
import { AccentFlow } from "./components/AccentFlow";
import { Captions } from "./components/Captions";

export const Remake: React.FC = () => {
  return (
    <AbsoluteFill style={{ backgroundColor: "#050b18" }}>
      <Starfield />
      {scriptBlocks.map((block) => (
        <Sequence
          key={block.id}
          from={(timing.starts as Record<string, number>)[block.id]}
          durationInFrames={(timing.frames as Record<string, number>)[block.id]}
        >
          <WireframeShape blockId={block.id} />
          <AccentFlow blockId={block.id} />
          <Captions text={block.text_en} />
        </Sequence>
      ))}
      <Audio src={staticFile("audio/full_narration.wav")} />
    </AbsoluteFill>
  );
};
```

- [ ] **Step 3: Generate the seed narration audio the composition now requires**

Run: `mkdir -p public/audio && ffmpeg -y -f lavfi -i anullsrc=r=44100:cl=mono -t 3 public/audio/full_narration.wav`
Expected: `public/audio/full_narration.wav` exists (~3s, matching the seed `timing.json`'s 90 frames @ 30fps).

- [ ] **Step 4: Run the type-check test**

Run: `npx tsc --noEmit`
Expected: no output, exit code 0.

- [ ] **Step 5: Run the full render smoke test**

Run: `npx remotion render src/index.ts Remake out/smoke.mp4 --frames=0-0`
Expected: completes without error.

Run: `ffprobe -v error -show_entries stream=width,height -of csv=p=0 out/smoke.mp4`
Expected: `1080,1920`

- [ ] **Step 6: Commit**

```bash
git add src/components/Starfield.tsx src/components/WireframeShape.tsx src/components/AccentFlow.tsx src/components/Captions.tsx src/Remake.tsx
git commit -m "feat: Remotion visual components and full Remake composition"
```

---

## Task 14: README

**Files:**
- Create: `README.md`

**Interfaces:** none (documentation only).

- [ ] **Step 1: Write the README**

```markdown
# Reference-Video Remake Pipeline

Runnable implementation of `remotion_translate_remake_spec.md` — see that
file for the full stage-by-stage spec, and
`docs/superpowers/specs/2026-08-16-remotion-remake-pipeline-design.md` for
the implementation decisions behind this scaffold.

## Setup

    pip install -r requirements.txt
    npm install

## Running the pipeline

Run one stage at a time and inspect the output before moving to the next —
several stages have manual acceptance checks (see the spec) that nothing
here automates.

1. **Frame extraction**
   `python scripts/stage1_extract_frames.py --input source.mp4`
   → `frames/frame_NNN.png`, `frames/scene_cuts.json`

2. **Transcription**
   `python scripts/stage2_transcribe.py --input source.mp4`
   → `transcript_fr.json`. Manually cross-check against burned-in captions
   visible in `frames/`.

3. **Translation**
   Ask Claude to translate `transcript_fr.json` into `transcript_en.json`
   (adds `target_duration_s` per segment). Then validate the timing budget:
   `python scripts/stage3_translate_helper.py --transcript transcript_en.json`

4. **Script segmentation**
   `python scripts/stage4_segment_script.py --transcript transcript_en.json --scene-cuts frames/scene_cuts.json`
   → `script_blocks.json`. Errors out if total duration is outside 30–60s.

5. **Voiceover**
   `python scripts/stage5_generate_voiceover.py --script-blocks script_blocks.json --mode placeholder`
   → `public/audio/full_narration.wav`, `timing.json`. Use `--mode elevenlabs`
   once `ELEVENLABS_API_KEY` is set.

6. **Visual mapping**
   Hand-author `visual_map.json` (one entry per block, informed by the
   Stage 1 frames), then validate:
   `python scripts/stage6_visual_map_helper.py --visual-map visual_map.json --script-blocks script_blocks.json`

7. **Remotion build / preview**
   `npm run preview` — opens Remotion Studio for iterating on `src/`.

8. **Rights gate**
   `python scripts/stage8_rights_gate.py --status`
   `python scripts/stage8_rights_gate.py --clear "<reason for the decision>"`
   `npm run render` refuses to run until this is cleared.

9. **Render**
   `npm run render` → `out/final.mp4`. Manual QA checklist in the spec:
   duration, caption legibility, audio/caption sync, safe-zone, rights
   clearance.

## Directory convention

    source.mp4              (you provide this)
    frames/                 (Stage 1, gitignored)
    transcript_fr.json      (Stage 2)
    transcript_en.json      (Stage 3, hand-authored with Claude)
    script_blocks.json      (Stage 4)
    public/audio/           (Stage 5, gitignored)
    timing.json             (Stage 5)
    visual_map.json         (Stage 6, hand-authored)
    src/                    (Stage 7 — Remotion project)
    rights_gate.json        (Stage 8, tracked — records the actual clearance decision)
    out/final.mp4           (Stage 9, gitignored)
```

- [ ] **Step 2: Verify every stage is documented**

Run: `python -c "import pathlib,re; t=pathlib.Path('README.md').read_text(); missing=[i for i in range(1,10) if f'{i}.' not in t and f'Stage {i}' not in t]; print('missing stages:', missing)"`
Expected: `missing stages: []`

- [ ] **Step 3: Commit**

```bash
git add README.md
git commit -m "docs: pipeline README with setup and per-stage usage"
```

---

## Task 15: End-to-end smoke test

**Files:**
- Test: `tests/test_end_to_end.py`

Ties every stage together against synthetic fixtures (a generated test
video standing in for the real French source, hand-written translation
fixtures standing in for the Claude-in-the-loop Stage 3 pass) to prove the
whole chain actually connects, before the real source video exists.

**Interfaces:**
- Consumes: every stage function produced by Tasks 4–10, plus `npm run render` via subprocess.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_end_to_end.py
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from scripts import (
    stage1_extract_frames,
    stage3_translate_helper,
    stage4_segment_script,
    stage5_generate_voiceover,
    stage6_visual_map_helper,
    stage8_rights_gate,
)
from scripts.common import ffmpeg_utils, io_utils

PROJECT_ROOT = Path(__file__).parent.parent


def _make_test_video(path, duration_s=40):
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", f"testsrc=duration={duration_s}:size=320x240:rate=1",
            str(path),
        ],
        capture_output=True, check=True,
    )


@pytest.mark.slow
def test_full_pipeline_synthetic_run_produces_final_render(tmp_path, monkeypatch):
    monkeypatch.chdir(PROJECT_ROOT)

    video = tmp_path / "source_test.mp4"
    _make_test_video(video, duration_s=40)

    # Stage 1: real ffmpeg run against the synthetic video.
    stage1_result = stage1_extract_frames.run_stage1(str(video), frames_dir="frames", fps=1)
    assert len(stage1_result["frames"]) == 40

    # Stage 2 is skipped here (no real speech in a synthetic testsrc video --
    # covered separately and marked slow in test_stage2_transcribe.py).
    # Stage 3: hand-written transcript_en.json standing in for the Claude pass,
    # one segment per scene cut so Stage 4's 1:1 mapping holds.
    scene_cuts = io_utils.read_json("frames/scene_cuts.json")
    transcript_en = [
        {
            "start_s": float(i),
            "end_s": float(i + 1),
            "text": "This is a placeholder narration segment for testing.",
            "target_duration_s": 1.0,
        }
        for i in range(len(scene_cuts))
    ] or [
        {"start_s": 0.0, "end_s": 40.0, "text": "This is a placeholder narration segment for testing.", "target_duration_s": 40.0}
    ]
    io_utils.write_json("transcript_en.json", transcript_en)

    budget_report = stage3_translate_helper.check_translation_budget("transcript_en.json")
    assert budget_report["all_ok"] is True

    # Stage 4: segment (may need padding to satisfy the 30-60s range; the
    # synthetic 40s video with 1 segment/scene-cut lands in range already).
    blocks = stage4_segment_script.segment_script(
        "transcript_en.json", "frames/scene_cuts.json", "script_blocks.json"
    )
    assert len(blocks) >= 1

    # Stage 5: placeholder voiceover + timing.json.
    timing = stage5_generate_voiceover.generate_placeholder_voiceover("script_blocks.json")
    assert timing["total_frames"] > 0

    # Stage 6: hand-written visual_map.json covering every block.
    visual_map = [
        {
            "block_id": b["id"],
            "frame_ref": b["visual_ref_frame"],
            "subject": "test-subject",
            "composition_notes": "synthetic fixture",
            "elements": ["background", "wireframe-shape", "caption"],
        }
        for b in blocks
    ]
    io_utils.write_json("visual_map.json", visual_map)
    vm_report = stage6_visual_map_helper.validate_visual_map("visual_map.json", "script_blocks.json")
    assert vm_report["ok"] is True

    # Stage 8: clear the rights gate for this test run.
    stage8_rights_gate.clear_gate("End-to-end pipeline smoke test -- not for publish.")

    # Stage 9: render.
    subprocess.run(["npm", "run", "render"], capture_output=True, text=True, check=True)

    assert Path("out/final.mp4").exists()
    duration = ffmpeg_utils.ffprobe_duration("out/final.mp4")
    expected_duration = timing["total_frames"] / timing["fps"]
    assert duration == pytest.approx(expected_duration, abs=0.5)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_end_to_end.py -v -m slow`
Expected: FAIL at the Stage 1 call if any earlier task is incomplete, or passes straight through if Tasks 1–14 are all done correctly (this test exercises no new production code — it only proves the wiring). If it fails, the failure should point at a specific stage's contract mismatch to fix, not at missing code.

- [ ] **Step 3: Fix any wiring issues found**

If the test fails, the fix is almost always a contract mismatch between two stages (e.g., a key name or shape difference) rather than new logic — trace the failing assertion back to the two adjacent tasks it connects and reconcile their interfaces as documented above.

- [ ] **Step 4: Run test to verify it passes, then clean up generated artifacts**

Run: `pytest tests/test_end_to_end.py -v -m slow`
Expected: PASS

Run: `git status`
Expected: shows `frames/`, `public/audio/`, `out/` as untracked-but-ignored (or absent, since they're gitignored) — confirm no generated media accidentally got staged. Reset any tracked JSON fixtures the test overwrote back to their seed content if needed:
```bash
git checkout -- script_blocks.json visual_map.json timing.json transcript_en.json 2>/dev/null || true
rm -f rights_gate.json
```

- [ ] **Step 5: Commit**

```bash
git add tests/test_end_to_end.py
git commit -m "test: end-to-end synthetic pipeline smoke test"
```

---

## Self-Review Notes

- **Spec coverage:** every stage (1–9) from `remotion_translate_remake_spec.md` maps to a task: Stage 1→Task 4, Stage 2→Task 5, Stage 3→Task 6, Stage 4→Task 7, Stage 5→Task 8, Stage 6→Task 9, Stage 7→Tasks 12–13, Stage 8→Tasks 10–11, Stage 9→Task 12 (`render` script) verified end-to-end in Task 15. The Tooling Summary and Directory Convention tables are reflected in `requirements.txt`/`package.json` and the final layout respectively.
- **README fix applied during review:** the first draft of Task 14's README directory-convention block listed `rights_gate.json` as gitignored while the design doc tracks it — corrected to match `.gitignore` (not ignored; it's small and records a real decision).
- **Type consistency:** `timing.json`'s `{frames, starts, total_frames, fps}` shape is identical from `timing_utils.compute_timing` (Task 2) through Stage 5 (Task 8) through `Root.tsx`/`Remake.tsx` (Tasks 12–13). `script_blocks.json`'s `{id, text_en, visual_ref_frame, target_duration_s}` shape is identical from Stage 4 (Task 7) through the seed data (Task 12) through `Remake.tsx` (Task 13). `visual_map.json`'s `{block_id, frame_ref, subject, composition_notes, elements}` shape is identical from Task 9's validator through Task 12's seed through Task 15's fixture.
