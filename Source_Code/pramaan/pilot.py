from __future__ import annotations

import json
import time
from pathlib import Path

from .asr import MODEL, transcribe


def select_pilot(rows: list[dict], count: int = 8) -> list[tuple[str, dict]]:
    """Select a deterministic varied sample by measurable signal metadata only."""
    if not 1 <= count <= 10:
        raise ValueError("Pilot count must be from 1 to 10")
    selected: list[tuple[str, dict]] = []
    used_sources: set[str] = set()

    def add(label: str, predicate, score) -> None:
        if len(selected) >= count:
            return
        candidates = [r for r in rows if r.get("source_filename") not in used_sources
                      and predicate(r) and 0 < float(r.get("duration_s", 0)) <= 30]
        if not candidates:
            return
        candidates.sort(key=lambda r: (score(r), r["source_filename"], r["segment_id"]))
        row = candidates[0]
        selected.append((label, row))
        used_sources.add(row["source_filename"])

    add("short_utterance_candidate", lambda r: .6 <= r["duration_s"] <= 1.4,
        lambda r: abs(r["duration_s"] - .9))
    add("short_medium_candidate", lambda r: 1.4 <= r["duration_s"] <= 3,
        lambda r: abs(r["duration_s"] - 2.2))
    add("mid_length_candidate", lambda r: 3 <= r["duration_s"] <= 6,
        lambda r: abs(r["duration_s"] - 4.5))
    add("long_candidate", lambda r: 8 <= r["duration_s"] <= 15,
        lambda r: -r["duration_s"])
    add("low_level_candidate", lambda r: .8 <= r["duration_s"] <= 15,
        lambda r: r.get("audio_quality", {}).get("rms_dbfs", 0))
    add("high_level_candidate", lambda r: .8 <= r["duration_s"] <= 15,
        lambda r: -r.get("audio_quality", {}).get("rms_dbfs", 0))
    stereo_sources = {r["source_filename"] for r in rows if int(r.get("original_channels", 1)) > 1}
    add("stereo_source_candidate", lambda r: .8 <= r["duration_s"] <= 15
        and r.get("source_filename") in stereo_sources, lambda r: abs(r["duration_s"] - 3))
    add("additional_source_candidate", lambda r: .8 <= r["duration_s"] <= 15,
        lambda r: abs(r["duration_s"] - 3))
    return selected[:count]


def run_pilot(manifest: Path, output_dir: Path, count: int = 8) -> dict:
    rows = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines() if line.strip()]
    selected = select_pilot(rows, count)
    output_dir.mkdir(parents=True, exist_ok=True)
    responses_dir = output_dir / "responses"
    responses_dir.mkdir(exist_ok=True)
    selection = []
    results = []
    for label, row in selected:
        clip = manifest.parent / row["audio_path"]
        selection.append({"selection_reason": label, "source_filename": row["source_filename"],
                          "original_file_id": row["original_file_id"], "segment_id": row["segment_id"],
                          "audio_path": row["audio_path"], "source_sha256": row["source_sha256"],
                          "start_s": row["start_s"], "end_s": row["end_s"], "duration_s": row["duration_s"],
                          "rms_dbfs": row.get("audio_quality", {}).get("rms_dbfs"),
                          "original_channels": row.get("original_channels"), "file_exists": clip.is_file()})
    (output_dir / "selection.json").write_text(json.dumps(selection, ensure_ascii=False, indent=2), encoding="utf-8")
    for selected_row in selection:
        clip = manifest.parent / selected_row["audio_path"]
        item = {**selected_row, "model": MODEL, "request_attempted": True}
        started = time.perf_counter()
        try:
            result = transcribe(clip)
            body = result["response"]
            item.update({"request_status": "success" if body.get("success", True) else "api_error",
                         "http_status": result.get("http_status"),
                         "returned_model": body.get("model"), "transcript": body.get("transcript", ""),
                         "detected_language_code": body.get("detected_language_code"),
                         "request_id": body.get("request_id"), "processing_time_s": body.get("processing_time"),
                         "adapter_elapsed_s": result.get("adapter_elapsed_s"), "truncated": body.get("truncated", False),
                         "raw_response": body})
            if not item["transcript"] and item["request_status"] == "success":
                item["request_status"] = "success_empty_transcript"
        except Exception as exc:
            item.update({"request_status": "failed", "http_status": None,
                         "error": f"{type(exc).__name__}: {exc}"})
        item.setdefault("adapter_elapsed_s", round(time.perf_counter() - started, 3))
        (responses_dir / f"{item['segment_id']}.json").write_text(
            json.dumps(item, ensure_ascii=False, indent=2), encoding="utf-8")
        results.append(item)
        (output_dir / "pilot_results.json").write_text(
            json.dumps({"model": MODEL, "attempted": len(results),
                        "successful": sum(x["request_status"] == "success" for x in results),
                        "empty": sum(x["request_status"] == "success_empty_transcript" for x in results),
                        "failed": sum(x["request_status"] == "failed" for x in results),
                        "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"model": MODEL, "attempted": len(results),
            "successful": sum(x["request_status"] == "success" for x in results),
            "empty": sum(x["request_status"] == "success_empty_transcript" for x in results),
            "failed": sum(x["request_status"] == "failed" for x in results),
            "output_dir": str(output_dir)}
