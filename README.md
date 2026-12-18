# Lecture Audio Pipeline

A four-stage Python pipeline: **FFmpeg compression → Groq Whisper transcription → OpenRouter extraction → validated JSON, Markdown notes and Anki CSV**. This is a clean revision of the uploaded modular pipeline, not a fresh implementation. It retains its four stages and the Cornell notes/glossary/flashcard outputs.

## 30-second reviewer demo: no account, API key or FFmpeg

From this directory with Python 3.10+:

```sh
python main.py --demo --out output/demo
python -m unittest -v
```

The demo supplies a **synthetic timestamped transcript and prerecorded *text* candidates**; it does not make a model or transcription call. It runs the same evidence validator and exporter used after live extraction. Inspect:

| Output | What to look for |
| --- | --- |
| `structured_notes.json` | Two Cornell notes and one glossary entry. Each cites a segment ID, time range and exact quotation span. |
| `lecture_notes.md` | A human-readable guide with time pointers and evidence quotes alongside the extracted interpretation. |
| `flashcards.csv` | Three two-column cards; the answer column is a source excerpt, not provider-generated CSV. |

For a local transcript and external candidate JSON:

```sh
python main.py --transcript fixtures/transcript.json --candidates fixtures/candidates.json --out output/local
```

Input contract: transcript JSON contains `segments`, whose entries have numeric `start` and `end` in seconds and a nonblank `text`. Local candidate records must use the generated ID (`S0001`, `S0002`, etc.) and a unique exact quote from that segment. See both fixtures for the full shape. Invalid evidence or schema aborts the run before publishing a result; empty arrays produce an explicit `no_evidence` status. Character offsets are half-open offsets into the cleaned segment; the time window is segment-level, not word-level. The validator verifies quotation provenance, not whether every model paraphrase is correct, or whether it covered every important point. Review the evidence columns before relying on the notes.

## Live audio `main.py` workflow

This path was **not** tested against live services. Use a short recording you have the right to share; live mode sends its compressed audio to Groq and its transcript to OpenRouter and the configured provider. These services may charge for requests.

1. Install [FFmpeg](https://ffmpeg.org/download.html) with the `libmp3lame` encoder and place it on PATH.
2. Install Python dependencies: `python -m pip install -r requirements.txt`.
3. Make fresh provider keys available as environment variables `GROQ_API_KEY` and `OPENROUTER_API_KEY`. Don't put keys in source or share them. Optionally set `GROQ_TRANSCRIPTION_MODEL` and `OPENROUTER_MODEL` to models available on your account; the analysis model must support JSON-object responses.
4. Run `python main.py path/to/lecture.m4a --out output/my-lecture`. Output must not already exist. Omit `--out` for a new unique run directory. Split audio before upload if the compressed file exceeds 25 MB. Inputs exceeding the analysis length cap also need splitting.
5. In Anki, import the CSV as front/back fields and skip the header during import.

Provider references: [Groq speech to text](https://console.groq.com/docs/speech-to-text) and [OpenRouter chat completions](https://openrouter.ai/docs/client-sdks/python/api-reference/chat).

The old one-file Gemini uploader is not distributed. Use the modular entry point above instead. This review bundle excludes the original recording, real transcript/notes, generated caches and credentials. Revoke and rotate any keys previously stored in code; deletion alone does not revoke credentials.

