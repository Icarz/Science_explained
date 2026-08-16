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
