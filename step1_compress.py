"""Stage 1: normalize audio with FFmpeg."""
from pathlib import Path
import subprocess


def compress_audio(input_filename, output_filename):
    source, output = Path(input_filename), Path(output_filename)
    if not source.is_file() or source.stat().st_size == 0:
        raise ValueError("audio input is missing or empty")
    command = [
        "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-n",
        "-i", str(source.absolute()), "-map", "0:a:0", "-vn", "-map_metadata", "-1",
        "-ar", "16000", "-ac", "1", "-c:a", "libmp3lame", "-b:a", "48k", str(output.absolute()),
    ]
    try:
        subprocess.run(command, check=True, timeout=300)
    except FileNotFoundError as exc:
        raise RuntimeError("install FFmpeg and put it on PATH") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("audio compression exceeded 5 minutes") from exc
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(f"FFmpeg failed (exit {exc.returncode})") from exc
    if output.stat().st_size > 25_000_000:
        raise ValueError("compressed audio exceeds the 25 MB direct-upload cap; split the recording first")

