from __future__ import annotations

import json
import os
import wave
from datetime import datetime, timezone
from pathlib import Path

REVIEW_CATEGORIES = ["CORRECT", "PARTIALLY_CORRECT", "INCORRECT", "NON_SPEECH", "UNCLEAR", "EMPTY"]


def load_pilot(results_path: Path) -> list[dict]:
    """Load and verify immutable Prisma outputs against the saved segment WAVs."""
    data = json.loads(results_path.read_text(encoding="utf-8"))
    rows = data.get("results")
    if not isinstance(rows, list) or len(rows) != 8:
        raise ValueError(f"Expected eight pilot results, found {len(rows) if isinstance(rows, list) else 'invalid'}")
    base = results_path.parent.parent
    main_manifest = base / "segments.jsonl"
    if not main_manifest.is_file():
        raise FileNotFoundError(f"Main source manifest is required for pilot provenance checks: {main_manifest}")
    source_rows = {r["segment_id"]: r for r in
                   (json.loads(line) for line in main_manifest.read_text(encoding="utf-8").splitlines() if line.strip())}
    seen_ids: set[str] = set()
    seen_sources: set[str] = set()
    for row in rows:
        sid = row["segment_id"]
        if sid in seen_ids:
            raise ValueError(f"Duplicate segment_id: {sid}")
        seen_ids.add(sid)
        if row["source_filename"] in seen_sources:
            raise ValueError(f"Pilot source repeated: {row['source_filename']}")
        seen_sources.add(row["source_filename"])
        if Path(row["source_filename"]).stem != row["original_file_id"]:
            raise ValueError(f"Source ID mismatch for {sid}")
        source = source_rows.get(sid)
        if not source:
            raise ValueError(f"Pilot segment is absent from the main source manifest: {sid}")
        for field in ("source_filename", "source_sha256", "audio_path"):
            if row.get(field) != source.get(field):
                raise ValueError(f"Pilot {field} does not match the main manifest for {sid}")
        for field in ("start_s", "end_s", "duration_s"):
            if abs(float(row[field]) - float(source[field])) > .005:
                raise ValueError(f"Pilot {field} does not match the main manifest for {sid}")
        if abs((row["end_s"] - row["start_s"]) - row["duration_s"]) > .005:
            raise ValueError(f"Timestamp/duration mismatch for {sid}")
        clip = base / row["audio_path"]
        if not clip.is_file():
            raise FileNotFoundError(f"Missing pilot clip for {sid}: {clip}")
        with wave.open(str(clip), "rb") as wav:
            decoded_duration = wav.getnframes() / wav.getframerate()
            if wav.getnframes() < 1 or abs(decoded_duration - row["duration_s"]) > .005:
                raise ValueError(f"WAV duration mismatch for {sid}: {decoded_duration}")
            if decoded_duration > 30:
                raise ValueError(f"Pilot clip exceeds REST limit: {sid}")
        raw = row.get("raw_response")
        if not isinstance(raw, dict):
            raise ValueError(f"Missing raw API response for {sid}")
        if raw.get("transcript", "") != row.get("transcript", ""):
            raise ValueError(f"Pilot transcript differs from raw response for {sid}")
        if raw.get("detected_language_code") != row.get("detected_language_code"):
            raise ValueError(f"Pilot language differs from raw response for {sid}")
    if len(seen_sources) != 8:
        raise ValueError("Pilot must map to eight distinct source recordings")
    return rows


def load_reviews(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    out: dict[str, dict] = {}
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        record = json.loads(line)
        sid = record["segment_id"]
        if sid in out:
            raise ValueError(f"Duplicate pilot review for {sid} at line {line_no}")
        if record.get("review_category") not in REVIEW_CATEGORIES:
            raise ValueError(f"Invalid review category for {sid}")
        out[sid] = record
    return out


def save_review(path: Path, record: dict, expected_ids: set[str]) -> None:
    """Upsert one review atomically; preserve every other decision and API response."""
    if record.get("segment_id") not in expected_ids:
        raise ValueError("Review segment is not part of this pilot")
    if record.get("review_category") not in REVIEW_CATEGORIES:
        raise ValueError("Invalid pilot review category")
    records = load_reviews(path)
    records[record["segment_id"]] = record
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as f:
        for sid in expected_ids:
            if sid in records:
                f.write(json.dumps(records[sid], ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def write_review_report(path: Path, pilot_rows: list[dict], reviews_path: Path) -> dict:
    reviews = load_reviews(reviews_path)
    counts = {category: sum(r.get("review_category") == category for r in reviews.values())
              for category in REVIEW_CATEGORIES}
    lines = ["# Pilot Saved Review Choices", "", f"Generated: {datetime.now(timezone.utc).isoformat()}", "",
             f"Pilot clips: {len(pilot_rows)}", f"Saved category choices: {len(reviews)}",
             f"Pending category choices: {len(pilot_rows) - len(reviews)}", "",
             "## Review counts", "", "| Category | Count |", "|---|---:|"]
    lines.extend(f"| {category} | {count} |" for category, count in counts.items())
    lines.extend(["", "## Persisted category choices", ""])
    if not reviews:
        lines.append("No category choices have been saved. No transcript or language corrections are claimed.")
    else:
        by_id = {r["segment_id"]: r for r in pilot_rows}
        for sid in [r["segment_id"] for r in pilot_rows if r["segment_id"] in reviews]:
            review = reviews[sid]
            original = by_id[sid]
            lines.extend([f"### {sid}", "", f"- Category: `{review['review_category']}`",
                          f"- Source: `{review['source_filename']}` ({review['start_s']:.3f}–{review['end_s']:.3f} s)",
                          f"- Prisma language: `{original.get('detected_language_code') or 'none'}`",
                          f"- Corrected language field: `{review.get('corrected_language') or 'not entered'}`",
                          f"- Prisma transcript: {json.dumps(original.get('transcript', ''), ensure_ascii=False)}",
                          f"- Saved transcript field (pre-filled from Prisma unless edited): {json.dumps(review.get('corrected_transcript', ''), ensure_ascii=False)}",
                          f"- Choice saved at: `{review.get('review_timestamp_utc', 'unknown')}`", ""])
            if review.get("review_origin"):
                lines[-1:-1] = [f"- Review source: `{review['review_origin']}`"]
            if review.get("review_evidence"):
                lines[-1:-1] = [f"- Review evidence: {review['review_evidence']}"]
    lines.extend(["## Interpretation", "",
                  "These counts reflect category choices persisted in the review JSONL. The app does not record playback events or reviewer identity, so the records cannot independently establish that each clip was listened to. Do not treat a saved CORRECT choice as a verified transcript or accuracy measurement. No result is inferred from model confidence, script, or an empty response. The saved record embeds the original raw Prisma response; any entered correction does not overwrite it.", ""])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return {"clips": len(pilot_rows), "reviewed": len(reviews), "pending": len(pilot_rows)-len(reviews), "counts": counts}
