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
