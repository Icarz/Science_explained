"""Stage 2 — Audio Extraction & Transcription.

Extracts audio, runs local faster-whisper, writes transcript_fr.json.
Cross-validating against burned-in captions (Stage 2's acceptance
criterion) is a manual step against Stage 1's frames/ output -- not
automatable here.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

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
