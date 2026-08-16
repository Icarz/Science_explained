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
