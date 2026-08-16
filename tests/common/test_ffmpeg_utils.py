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
