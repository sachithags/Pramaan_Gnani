from __future__ import annotations

import json
import math
import os
import tempfile
import unittest
import wave
import zipfile
from pathlib import Path
from unittest.mock import patch

import numpy as np
from scipy.io.wavfile import write as wav_write

from pramaan.asr import transcribe_manifest
from pramaan.export import export_dataset
from pramaan.profile import inventory_zip
from pramaan.segment import segment_archive
from pramaan.pilot import select_pilot
from pramaan.pilot_review import load_pilot, load_reviews, save_review, write_review_report


def make_wav(path: Path, rate: int, pieces: list[tuple[float, float]], channels: int = 1) -> None:
    values = []
    for seconds, amplitude in pieces:
        n = int(seconds * rate)
        t = np.arange(n, dtype=np.float32) / rate
        mono = amplitude * np.sin(2 * math.pi * 280 * t) if amplitude else np.zeros(n, dtype=np.float32)
        if channels > 1:
            other = amplitude * np.sin(2 * math.pi * 350 * t) if amplitude else np.zeros(n, dtype=np.float32)
            signal = np.column_stack((mono, other))
        else:
            signal = mono
        values.append(signal)
    audio = np.concatenate(values)
    wav_write(path, rate, np.clip(audio * 32767, -32768, 32767).astype(np.int16))


def config() -> dict:
    return {"pipeline_version": "test-1", "target_sample_rate_hz": 16000,
            "frame_ms": 30, "hop_ms": 10, "energy_floor_dbfs": -42.0,
            "speech_candidate_min_s": .18, "merge_gap_s": .2,
            "utterance_min_s": .18, "utterance_max_s": 3.0}


class PipelineTests(unittest.TestCase):
    def test_pilot_selection_is_varied_and_source_disjoint(self):
        durations = [.9, 2.2, 4.5, 12.0, 1.1, 3.7, 3.0, 3.0]
        rows = [{"source_filename": f"audio_{i:03}.wav", "segment_id": f"s{i}",
                 "duration_s": duration, "original_channels": 2 if i == 6 else 1,
                 "audio_quality": {"rms_dbfs": -45 + i * 5}}
                for i, duration in enumerate(durations)]
        selected = select_pilot(rows, 8)
        self.assertEqual(len(selected), 8)
        self.assertEqual(len({row["source_filename"] for _, row in selected}), 8)
        self.assertIn("stereo_source_candidate", {reason for reason, _ in selected})
        with self.assertRaises(ValueError):
            select_pilot(rows, 11)

    def test_pilot_review_mapping_persistence_and_report(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); final = root / "final_dataset"; audio = final / "audio"; audio.mkdir(parents=True)
            pilot_dir = final / "asr_pilot"; pilot_dir.mkdir()
            rows = []
            for i in range(8):
                sid = f"audio_{i:03}_0000000000"
                name = f"{sid}.wav"
                make_wav(audio / name, 16000, [(1.0, .1)])
                raw = {"success": True, "request_id": f"req-{i}", "transcript": f"model {i}",
                       "model": "prisma-v3.0", "detected_language_code": "kn-IN"}
                rows.append({"segment_id": sid, "source_filename": f"audio_{i:03}.wav",
                             "original_file_id": f"audio_{i:03}", "audio_path": f"audio/{name}",
                             "source_sha256": f"hash-{i}", "start_s": 2.0, "end_s": 3.0,
                             "duration_s": 1.0, "request_status": "success", "http_status": 200,
                             "transcript": raw["transcript"], "detected_language_code": "kn-IN",
                             "raw_response": raw})
            results = pilot_dir / "pilot_results.json"
            results.write_text(json.dumps({"results": rows}), encoding="utf-8")
            (final / "segments.jsonl").write_text(
                "".join(json.dumps({k: r[k] for k in ("segment_id", "source_filename", "source_sha256",
                       "audio_path", "start_s", "end_s", "duration_s")}) + "\n" for r in rows),
                encoding="utf-8")
            checked = load_pilot(results)
            self.assertEqual(len(checked), 8)
            review_path = pilot_dir / "pilot_human_review.jsonl"
            record = {"segment_id": rows[0]["segment_id"], "source_filename": rows[0]["source_filename"],
                      "start_s": 2.0, "end_s": 3.0, "review_category": "PARTIALLY_CORRECT",
                      "prisma_raw_response": rows[0]["raw_response"], "prisma_transcript": "model 0",
                      "prisma_language": "kn-IN", "corrected_transcript": "human correction",
                      "corrected_language": "kn-IN", "review_timestamp_utc": "2026-12-21T00:00:00+00:00"}
            save_review(review_path, record, {r["segment_id"] for r in rows})
            # Reload from disk to simulate application restart.
            loaded = load_reviews(review_path)
            self.assertEqual(loaded[record["segment_id"]]["prisma_raw_response"], rows[0]["raw_response"])
            self.assertEqual(loaded[record["segment_id"]]["corrected_transcript"], "human correction")
            report = root / "PILOT_HUMAN_REVIEW_REPORT.md"
            summary = write_review_report(report, checked, review_path)
            self.assertEqual(summary["pending"], 7)
            self.assertEqual(summary["counts"]["PARTIALLY_CORRECT"], 1)
            self.assertIn("human correction", report.read_text(encoding="utf-8"))

    def test_profile_hash_and_invalid_member_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); audio = root / "good.wav"; make_wav(audio, 16000, [(.4, .1)])
            archive = root / "source.zip"
            with zipfile.ZipFile(archive, "w") as z:
                z.write(audio, "good.wav"); z.writestr("broken.wav", b"not a wav")
            rows = inventory_zip(archive, root / "profile")
            self.assertEqual(len(rows), 2)
            good = next(x for x in rows if x["file_name"] == "good.wav")
            bad = next(x for x in rows if x["file_name"] == "broken.wav")
            self.assertEqual(good["processing_status"], "profiled")
            self.assertEqual(good["sha256"], __import__("hashlib").sha256(audio.read_bytes()).hexdigest())
            self.assertEqual(bad["processing_status"], "profile_failed")

    def test_short_timestamp_long_split_stereo_and_cache_resume(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); short = root / "short.wav"; long = root / "long.wav"; silent = root / "silent.wav"; broken = root / "broken.wav"
            make_wav(short, 16000, [(.7, 0), (.35, .1), (.5, 0)])
            make_wav(long, 48000, [(18, .1)], channels=2)
            make_wav(silent, 16000, [(1.0, 0)])
            broken.write_bytes(b"invalid")
            archive = root / "source.zip"
            with zipfile.ZipFile(archive, "w") as z:
                z.write(short, "short.wav"); z.write(long, "long.wav"); z.write(silent, "silent.wav"); z.write(broken, "broken.wav")
            out = root / "out"
            rows = segment_archive(archive, out, ["short.wav", "long.wav", "silent.wav", "broken.wav"], config())
            short_rows = [x for x in rows if x["original_file_id"] == "short"]
            long_rows = [x for x in rows if x["original_file_id"] == "long"]
            self.assertEqual(len(short_rows), 1)
            self.assertGreater(short_rows[0]["start_s"], .55)
            self.assertLess(short_rows[0]["start_s"], .8)
            self.assertLessEqual(max(x["duration_s"] for x in long_rows), 3.01)
            self.assertTrue(all(x["stereo_channel_profile"] for x in long_rows))
            self.assertTrue(all((out / x["audio_path"]).is_file() for x in rows))
            cache_before = json.loads((out / "cache.json").read_text(encoding="utf-8"))
            self.assertEqual(cache_before["broken.wav"]["status"], "failed")
            self.assertEqual(cache_before["silent.wav"]["segments"], [])
            rows_again = segment_archive(archive, out, ["short.wav", "long.wav", "silent.wav", "broken.wav"], config())
            cache_after = json.loads((out / "cache.json").read_text(encoding="utf-8"))
            self.assertEqual([x["segment_id"] for x in rows], [x["segment_id"] for x in rows_again])
            self.assertEqual(cache_before["short.wav"]["processing_runtime_s"], cache_after["short.wav"]["processing_runtime_s"])

    def test_gnani_adapter_blocks_without_key_and_export_merges_review(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); audio_dir = root / "audio"; audio_dir.mkdir()
            clip = audio_dir / "a.wav"; make_wav(clip, 16000, [(.3, .1)])
            rows = [{"segment_id": "s1", "audio_path": "audio/a.wav", "review_status": "HUMAN_REVIEW",
                     "model_outputs": {}, "language": None, "transcript": "", "original_file_id": "a"}]
            manifest = root / "segments.jsonl"
            manifest.write_text(json.dumps(rows[0]) + "\n", encoding="utf-8")
            # Keep the configured project .env out of this no-credential unit test.
            with patch("pramaan.asr._load_project_env"), patch.dict(os.environ, {}, clear=True):
                stats = transcribe_manifest(manifest)
            self.assertEqual(stats["blocked"], 1)
            blocked = json.loads(manifest.read_text(encoding="utf-8"))
            self.assertEqual(blocked["model_outputs"]["gnani_prisma_v3"]["status"], "blocked")
            self.assertEqual(blocked["transcript"], "")
            self.assertEqual(blocked["review_status"], "HUMAN_REVIEW")
            (root / "reviewed_decisions.jsonl").write_text(json.dumps({"segment_id": "s1", "language": "kn",
                "transcript": "human checked", "review_status": "ACCEPT", "human_reviewed": True,
                "human_verified": True}) + "\n", encoding="utf-8")
            report = export_dataset(manifest, root)
            self.assertEqual(report["accepted"], 1)
            self.assertEqual(report["human_reviewed_records_merged"], 1)
            accepted = json.loads((root / "accepted.jsonl").read_text(encoding="utf-8"))
            self.assertEqual(accepted["transcript"], "human checked")
            self.assertTrue(accepted["audio_path_exists"])

    def test_export_rejects_missing_audio_path(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); manifest = root / "segments.jsonl"
            manifest.write_text(json.dumps({"segment_id": "lost", "audio_path": "audio/missing.wav",
                                            "review_status": "HUMAN_REVIEW"}) + "\n", encoding="utf-8")
            with self.assertRaises(FileNotFoundError):
                export_dataset(manifest, root)


if __name__ == "__main__":
    unittest.main()
