"""Compress → transcribe → validate structured study material → export."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import shutil
import sys
import tempfile
from uuid import uuid4

from step1_compress import compress_audio
from step2_transcribe import transcribe_audio
from step3_analyze import analyze_transcript
from step4_export import export_deliverables

FIXTURES = Path(__file__).parent / "fixtures"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio", nargs="?", type=Path, help="audio file to send to the configured providers")
    parser.add_argument("--transcript", type=Path, help="existing Groq-style verbose JSON")
    parser.add_argument("--candidates", type=Path, help="read model-shaped candidate JSON locally instead of calling OpenRouter")
    parser.add_argument("--demo", action="store_true", help="run only the synthetic fixture, with no network")
    parser.add_argument("--out", type=Path, help="directory to create; must not already exist")
    args = parser.parse_args(argv)
    if sum((bool(args.audio), bool(args.transcript), args.demo)) != 1:
        parser.error("choose one of an audio file, --transcript, or --demo")
    if args.candidates and not args.transcript:
        parser.error("--candidates requires --transcript")
    target = args.out or (Path("output") / (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8]))
    try:
        if target.exists() or target.is_symlink():
            raise ValueError(f"output already exists: {target}")
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent, prefix=".lecture-") as temp:
            working = Path(temp)
            transcript, candidates, mode = args.transcript, args.candidates, "openrouter"
            if args.demo:
                transcript, candidates, mode = FIXTURES / "transcript.json", FIXTURES / "candidates.json", "synthetic_fixture"
            elif args.audio:
                compressed = working / "compressed.mp3"
                compress_audio(args.audio, compressed)
                transcript = working / "transcript.json"
                transcribe_audio(compressed, transcript)
                compressed.unlink()
            if args.candidates:
                mode = "local_candidates"
            notes = analyze_transcript(transcript, candidates=candidates, mode=mode)
            export_deliverables(notes, working)
            if args.audio:
                transcript.unlink()  # Raw provider output is not part of the deliverable.
            target.mkdir()  # Reserve a new destination; never replace an earlier result.
            try:
                for entry in working.iterdir():
                    entry.rename(target / entry.name)
            except OSError:
                shutil.rmtree(target)
                raise
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"lecture-pipeline: {exc}", file=sys.stderr)
        return 1
    print(f"{notes['status']}: {len(notes['cornell_notes'])} notes, {len(notes['glossary'])} glossary entries. Output: {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

