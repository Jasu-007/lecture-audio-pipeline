"""Stage 4: deterministic JSON, Markdown and Anki CSV from validated records."""
import csv
import html
import json
from pathlib import Path
import re


def markdown_cell(text):
    text = html.escape(" ".join(text.split()), quote=False)
    return re.sub(r"([\\\x60*_{}\[\]()#+.!|~])", r"\\\1", text)


def source_label(evidence):
    seconds = evidence["start_ms"] // 1000
    return f"{seconds // 60}:{seconds % 60:02} ({evidence['segment_id']})"


def safe_csv_cell(text):
    text = text.strip()
    return "'" + text if text.startswith(("=", "+", "-", "@")) else text


def export_deliverables(data, directory):
    path = Path(directory)
    (path / "structured_notes.json").write_text(json.dumps(data, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    lines = ["# Lecture Study Guide", "", "## Cornell Notes", "",
             "| Source | Cue / question | Concept | Explanation | Evidence quote |",
             "|---|---|---|---|---|"]
    cards = []
    for note in data["cornell_notes"]:
        evidence = note["evidence"]
        cells = [source_label(evidence), note["cue_question"], note["main_concept"],
                 note["supporting_explanation"], evidence["quote"]]
        lines.append("| " + " | ".join(map(markdown_cell, cells)) + " |")
        cards.append((note["cue_question"], evidence["quote"]))
    lines.extend(["", "## Glossary", "", "| Source | Term | Definition | Evidence quote |", "|---|---|---|---|"])
    for item in data["glossary"]:
        evidence = item["evidence"]
        cells = [source_label(evidence), item["term"], item["definition"], evidence["quote"]]
        lines.append("| " + " | ".join(map(markdown_cell, cells)) + " |")
        cards.append((f"What is {item['term']}?", evidence["quote"]))
    if data["status"] == "no_evidence":
        lines.extend(["", "No supported notes or glossary entries were supplied."])
    (path / "lecture_notes.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    with (path / "flashcards.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(("front", "back"))
        for front, back in dict.fromkeys(cards):
            writer.writerow((safe_csv_cell(front), safe_csv_cell(back)))

