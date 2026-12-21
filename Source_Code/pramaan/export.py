from __future__ import annotations

import csv
import json
from pathlib import Path
from collections import Counter


def export_dataset(manifest: Path, output_dir: Path) -> dict:
    rows = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines() if line.strip()]
    reviewed_path = manifest.parent / "reviewed_decisions.jsonl"
    reviewed: dict[str, dict] = {}
    if reviewed_path.exists():
        for line in reviewed_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                record = json.loads(line)
                reviewed[record["segment_id"]] = record
        for row in rows:
            if row["segment_id"] in reviewed:
                row.update(reviewed[row["segment_id"]])
    for row in rows:
        audio = Path(row["audio_path"])
        row["audio_path_exists"] = (audio if audio.is_absolute() else manifest.parent / audio).is_file()
    missing = [r["segment_id"] for r in rows if not r["audio_path_exists"]]
    if missing:
        raise FileNotFoundError(f"{len(missing)} segment audio paths do not exist; first: {missing[0]}")
    output_dir.mkdir(parents=True, exist_ok=True)
    def write_jsonl(name: str, values: list[dict]) -> None:
        with (output_dir / name).open("w", encoding="utf-8") as f:
            for row in values:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
    write_jsonl("metadata.jsonl", rows)
    write_jsonl("dataset.jsonl", rows)  # compatibility alias for existing reviewers
    accepted = [x for x in rows if x["review_status"] == "ACCEPT"]
    review = [x for x in rows if x["review_status"] == "HUMAN_REVIEW"]
    rejected = [x for x in rows if x["review_status"] == "REJECT"]
    write_jsonl("accepted.jsonl", accepted)
    write_jsonl("human_review.jsonl", review)
    write_jsonl("rejected.jsonl", rejected)
    if rows:
        with (output_dir / "metadata.csv").open("w", newline="", encoding="utf-8") as f:
            fields = list(dict.fromkeys(k for row in rows for k in row))
            writer = csv.DictWriter(f, fieldnames=fields); writer.writeheader(); writer.writerows(rows)
    language_counts = Counter((x.get("language") or "unlabelled") for x in rows)
    language_summary = {"segments": len(rows), "labelled_segments": sum(v for k, v in language_counts.items() if k != "unlabelled"),
                        "unlabelled_segments": language_counts.get("unlabelled", 0),
                        "distribution": {k: language_counts[k] for k in sorted(language_counts) if k != "unlabelled"},
                        "note": "No language model or manually confirmed language labels were available in the baseline run."}
    (output_dir / "language_summary.json").write_text(json.dumps(language_summary, indent=2), encoding="utf-8")
    cache_path = output_dir / "cache.json"
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    source_files = []
    for member, value in cache.items():
        source_files.append({"source_filename": member, "source_id": Path(member).stem,
                             "source_sha256": value.get("sha256"), "status": "segmented" if value.get("pipeline_version") else "unknown",
                             "activity_candidate_count": len(value.get("segments", [])),
                             "processing_runtime_s": value.get("processing_runtime_s")})
    inventory_path = output_dir.parent.parent / "Quality_Analysis" / "dataset_inventory.csv"
    inventory_count = None
    if inventory_path.exists():
        with inventory_path.open(encoding="utf-8", newline="") as f:
            inventory = list(csv.DictReader(f))
        inventory_count = len(inventory)
        by_name = {Path(name).name: value for name, value in cache.items()}
        for item in inventory:
            name = item["file_name"]
            if name in by_name and by_name[name].get("status") == "completed":
                item["processing_status"] = "activity_candidate_generation_complete"
                item["candidate_count"] = len(by_name[name].get("segments", []))
            elif name in by_name and by_name[name].get("status") == "failed":
                item["processing_status"] = "segment_processing_failed"
                item["candidate_count"] = 0
                item["error"] = by_name[name].get("error")
            else:
                item["processing_status"] = "profiled_not_attempted"
                item["candidate_count"] = 0
            source_files.append({"source_filename": name, "source_id": Path(name).stem,
                                 "source_sha256": item.get("sha256"), "status": item["processing_status"],
                                 "activity_candidate_count": item["candidate_count"],
                                 "duration_s": float(item.get("duration_s") or 0),
                                 "integrity": item.get("integrity"), "error": item.get("error")})
        # Inventory entries supersede the lightweight cache rows.
        source_files = [x for x in source_files if "duration_s" in x]
    (output_dir / "processing_manifest.json").write_text(json.dumps({
        "pipeline_version": rows[0].get("pipeline_version") if rows else None,
        "source_files_profiled": inventory_count, "source_files_with_segment_pass": len(cache),
        "source_files_attempted": len(cache),
        "source_files_succeeded": sum(x.get("status") == "completed" for x in cache.values()),
        "source_files_failed": sum(x.get("status") == "failed" for x in cache.values()), "source_file_status": source_files,
        "segments_exported": len(rows), "human_reviewed_decision_file": str(reviewed_path.name),
        "model_execution": {"gnani_prisma_v3": "blocked_missing_credentials" if not any(x.get("asr_model_version") for x in rows) else "partially_or_fully_run",
                            "language_id": "not_run", "diarization": "not_run", "sound_event_classifier": "not_run"}
    }, indent=2), encoding="utf-8")
    report = {
        "source_manifest": manifest.name, "segments": len(rows),
        "source_files_profiled": inventory_count,
        "source_files_segmented": len({x["original_file_id"] for x in rows}),
        "file_processing_runtime_sum_s": round(sum(v.get("processing_runtime_s", 0.0) for v in cache.values()), 3),
        "runtime_semantics": "Sum of per-file processing times in cache.json; excludes source archive read, hashing, and shell startup.",
        "audio_paths_checked": len(rows), "missing_audio_paths": len(missing),
        "accepted": len(accepted), "human_review": len(review), "rejected": len(rejected),
        "processing_failures": sum(x.get("status") == "failed" for x in cache.values()),
        "asr_attempted": sum(x.get("model_outputs", {}).get("gnani_prisma_v3", {}).get("status") == "completed" for x in rows),
        "asr_blocked_missing_credentials": sum(x.get("model_outputs", {}).get("gnani_prisma_v3", {}).get("status") == "blocked" for x in rows),
        "language_labelled_segments": sum(bool(x.get("language")) for x in rows),
        "diarized_segments": sum(bool(x.get("speaker_id")) for x in rows),
        "event_predicted_segments": sum(x.get("event_type") not in (None, "unknown_acoustic_activity") for x in rows),
        "human_reviewed_records_merged": len(reviewed), "language_distribution": {},
        "transcript_metrics": {"wer": None, "cer": None, "reason": "No human reference transcripts were supplied."},
        "event_metrics": {"reason": "No reference event labels or sound-event classifier were available."},
        "speaker_split": None,
        "decision_note": "Energy activity is not proof of human speech. Reviewed corrections are merged by segment_id; human verification is preserved as a separate field."
    }
    (output_dir / "quality_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
