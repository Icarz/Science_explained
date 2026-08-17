import os
import shutil
import subprocess
import tempfile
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

# 8 words in the placeholder narration text below, at Stage 3's default
# 2.5 words/second budget: 8 / 2.5 = 3.2s exactly (0% delta, well inside
# the +/-15% tolerance). Every per-scene-cut transcript segment below
# uses this duration to stay in budget.
PLACEHOLDER_TEXT = "This is a placeholder narration segment for testing."
PLACEHOLDER_TARGET_DURATION_S = 3.2


def _make_test_video(path, duration_s=40, group_len_s=3):
    """Builds a synthetic video with real, reliably-detected scene cuts.

    A smooth `testsrc` gradient (the original approach) never crosses
    Stage 1's default scene-change threshold (0.4) -- ffmpeg's scene
    detector reports zero cuts for it, which breaks Stage 4's 1:1
    transcript-segment/scene-cut requirement downstream. Instead, this
    builds `duration_s` seconds of video as alternating flat black/white
    blocks (~`group_len_s` seconds each) concatenated via the ffmpeg
    concat demuxer, which preserves exact per-segment durations. Adjacent
    black/white blocks are maximally different, so every block boundary
    reliably registers as a scene cut, and the total video duration is
    exactly `duration_s` seconds (still `duration_s` frames at fps=1).
    """
    colors = ["black", "white"]
    groups = []
    remaining = duration_s
    idx = 0
    while remaining > 0:
        length = min(group_len_s, remaining)
        groups.append((colors[idx % len(colors)], length))
        remaining -= length
        idx += 1

    tmp_dir = tempfile.mkdtemp()
    try:
        list_path = os.path.join(tmp_dir, "list.txt")
        seg_paths = []
        for i, (color, length) in enumerate(groups):
            seg_path = os.path.join(tmp_dir, f"seg_{i:03d}.mp4")
            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-f", "lavfi", "-i", f"color=c={color}:size=320x240:rate=1:d={length}",
                    "-r", "1", seg_path,
                ],
                capture_output=True, check=True,
            )
            seg_paths.append(seg_path)

        with open(list_path, "w") as f:
            for seg_path in seg_paths:
                f.write(f"file '{seg_path}'\n")

        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", list_path, "-c", "copy", str(path)],
            capture_output=True, check=True,
        )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


@pytest.fixture
def restore_pipeline_artifacts():
    """Undo everything this test writes into the real project root.

    The test runs the real pipeline in-place (Stage 8 clears the actual
    rights_gate.json, Stages 4/5/6 overwrite the tracked seed JSON files),
    so without this the repo is left dirty -- and, worse, the rights gate
    is left permanently cleared, silently disarming the pipeline's one
    hard safety control. Runs on teardown even if an assertion fails.
    """
    yield
    # rights_gate.json is untracked: the gate must be closed again.
    try:
        os.remove(PROJECT_ROOT / "rights_gate.json")
    except FileNotFoundError:
        pass

    # These are tracked seed fixtures: restore their committed contents.
    subprocess.run(
        ["git", "checkout", "--", "script_blocks.json", "visual_map.json", "timing.json"],
        cwd=PROJECT_ROOT, capture_output=True, text=True,
    )

    # transcript_en.json is NOT tracked, so `git checkout` can't restore it.
    try:
        os.remove(PROJECT_ROOT / "transcript_en.json")
    except FileNotFoundError:
        pass


@pytest.mark.slow
def test_full_pipeline_synthetic_run_produces_final_render(
    tmp_path, monkeypatch, restore_pipeline_artifacts
):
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
            "text": PLACEHOLDER_TEXT,
            "target_duration_s": PLACEHOLDER_TARGET_DURATION_S,
        }
        for i in range(len(scene_cuts))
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

    # Stage 9: render. Resolved via shutil.which so this also works on Windows,
    # where "npm" is npm.CMD and subprocess.run(["npm", ...]) without shell=True
    # can't locate it directly.
    npm_cmd = shutil.which("npm") or "npm"
    subprocess.run([npm_cmd, "run", "render"], capture_output=True, text=True, check=True)

    assert Path("out/final.mp4").exists()
    duration = ffmpeg_utils.ffprobe_duration("out/final.mp4")
    expected_duration = timing["total_frames"] / timing["fps"]
    assert duration == pytest.approx(expected_duration, abs=0.5)
