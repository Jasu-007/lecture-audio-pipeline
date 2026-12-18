"""Stage 2: transcribe with Groq, returning native verbose JSON."""
import os
from pathlib import Path


def transcribe_audio(audio_filename, output_filename):
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise ValueError("set GROQ_API_KEY to run live transcription")
    try:
        from groq import Groq
    except ImportError as exc:
        raise RuntimeError("install requirements.txt to run live transcription") from exc
    try:
        client = Groq(api_key=api_key, timeout=150.0, max_retries=1)
        with Path(audio_filename).open("rb") as audio:
            result = client.audio.transcriptions.create(
                file=("lecture.mp3", audio.read()),
                model=os.environ.get("GROQ_TRANSCRIPTION_MODEL", "whisper-large-v3"),
                response_format="verbose_json", timestamp_granularities=["segment"],
            )
        content = result.model_dump_json(indent=2)
    except Exception as exc:
        raise RuntimeError(f"transcription failed ({type(exc).__name__}); see Groq account status and configuration") from None
    Path(output_filename).write_text(content, encoding="utf-8")

