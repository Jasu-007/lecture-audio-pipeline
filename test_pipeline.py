import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave

from step1_compress import compress_audio
from step3_analyze import normalize_transcript, read_json, validate_candidates
from step4_export import markdown_cell, safe_csv_cell

ROOT = Path(__file__).resolve().parent


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.segments = normalize_transcript(read_json(ROOT / "fixtures/transcript.json"))
        self.candidates = read_json(ROOT / "fixtures/candidates.json")

    def run_cli(self, *arguments):
        return subprocess.run([sys.executable, str(ROOT / "main.py"), *map(str, arguments)],
                              capture_output=True, text=True)

    def test_demo_cli_artifacts_and_citations(self):
        with tempfile.TemporaryDirectory() as root:
            out = Path(root) / "result"
            result = self.run_cli("--demo", "--out", out)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual({"structured_notes.json", "lecture_notes.md", "flashcards.csv"},
                             {item.name for item in out.iterdir()})
            structured = read_json(out / "structured_notes.json")
            self.assertEqual("synthetic_fixture", structured["mode"])
            self.assertEqual(2, len(structured["cornell_notes"]))
            self.assertEqual(1, len(structured["glossary"]))
            for note in structured["cornell_notes"] + structured["glossary"]:
                ev = note["evidence"]
                seg = next(s for s in self.segments if s["segment_id"] == ev["segment_id"])
                self.assertEqual(ev["quote"], seg["text"][ev["char_start"]:ev["char_end"]])
                self.assertEqual((seg["start_ms"], seg["end_ms"]), (ev["start_ms"], ev["end_ms"]))
            with (out / "flashcards.csv").open(newline="", encoding="utf-8") as f:
                rows = list(csv.reader(f))
            self.assertEqual(["front", "back"], rows[0])
            self.assertEqual(3, len(rows[1:]))
            self.assertTrue(all(len(row) == 2 for row in rows))
            self.assertIn("0:08", (out / "lecture_notes.md").read_text(encoding="utf-8"))

    def test_bad_evidence_cli_leaves_no_output(self):
        with tempfile.TemporaryDirectory() as root:
            out = Path(root) / "result"
            bad = Path(root) / "candidates.json"
            self.candidates["cornell_notes"][0]["quote"] = "Invented evidence."
            bad.write_text(json.dumps(self.candidates))
            result = self.run_cli("--transcript", ROOT / "fixtures/transcript.json", "--candidates", bad, "--out", out)
            self.assertEqual(1, result.returncode)
            self.assertIn("does not occur", result.stderr)
            self.assertFalse(out.exists())
            self.assertFalse(list(Path(root).glob(".lecture-*")))

    def test_refuses_stale_existing_result(self):
        with tempfile.TemporaryDirectory() as root:
            out = Path(root) / "result"
            out.mkdir()
            stale = out / "structured_notes.json"
            stale.write_text("old")
            result = self.run_cli("--demo", "--out", out)
            self.assertEqual(1, result.returncode)
            self.assertEqual("old", stale.read_text())

    def test_missing_invalid_and_ambiguous_evidence(self):
        self.candidates["cornell_notes"][0]["segment_id"] = "S9999"
        with self.assertRaisesRegex(ValueError, "unknown segment"):
            validate_candidates(self.segments, self.candidates, "test")
        self.candidates["cornell_notes"][0]["segment_id"] = "S0002"
        self.candidates["cornell_notes"][0]["quote"] = "i"
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            validate_candidates(self.segments, self.candidates, "test")

    def test_schema_rejects_generated_csv_field(self):
        self.candidates["flashcards_csv"] = "front,back"
        with self.assertRaises(ValueError):
            validate_candidates(self.segments, self.candidates, "test")

    def test_no_evidence_is_explicit_and_deterministic(self):
        candidates = {"cornell_notes": [], "glossary": []}
        first = validate_candidates(self.segments, candidates, "test")
        self.assertEqual("no_evidence", first["status"])
        self.assertEqual(first, validate_candidates(self.segments, candidates, "test"))

    def test_input_schema_rejects_invalid_timestamps(self):
        for start in [True, float("nan"), -3, "0", 3.0]:
            with self.subTest(start=start), self.assertRaises(ValueError):
                normalize_transcript({"segments": [{"start": start, "end": 1.0, "text": "text"}]})

    def test_export_sanitizes_delimiters_html_and_formulas(self):
        value = markdown_cell("A|B\n[x](https://example.test) <script>")
        self.assertIn(r"A\|B", value)
        self.assertIn(r"\[x\]", value)
        self.assertIn("&lt;script&gt;", value)
        self.assertNotIn("\n", value)
        self.assertEqual("'=2+2", safe_csv_cell(" =2+2"))

    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg is not installed")
    def test_offline_ffmpeg_on_synthetic_wav(self):
        with tempfile.TemporaryDirectory() as root:
            source, target = Path(root) / "fixture.wav", Path(root) / "compressed.mp3"
            with wave.open(str(source), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(16000)
                wav.writeframes(bytes(16000))
            compress_audio(source, target)
            self.assertGreater(target.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()

