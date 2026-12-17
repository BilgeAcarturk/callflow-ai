
import os
import subprocess
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]

MODEL_PATH = Path(
    os.getenv(
        "WHISPER_MODEL_PATH",
        str(PROJECT_ROOT / "tools/models/ggml-base.bin"),
    )
)


def transcribe_audio(audio_path: str) -> str:
    audio_file = Path(audio_path).resolve()

    if not audio_file.is_file():
        raise FileNotFoundError(audio_file)

    with tempfile.TemporaryDirectory() as temp_dir:
        wav_path = Path(temp_dir) / "audio.wav"
        output_path = Path(temp_dir) / "transcript"

        subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", str(audio_file),
                "-ar", "16000",
                "-ac", "1",
                "-c:a", "pcm_s16le",
                str(wav_path),
            ],
            check=True,
            capture_output=True,
            timeout=120,
        )

        subprocess.run(
            [
                "whisper-cli",
                "-m", str(MODEL_PATH),
                "-f", str(wav_path),
                "-l", "tr",
                "-otxt",
                "-of", str(output_path),
            ],
            check=True,
            capture_output=True,
            timeout=120,
        )

        transcript_file = Path(
            str(output_path) + ".txt"
        )

        return transcript_file.read_text(
            encoding="utf-8"
        ).strip()
