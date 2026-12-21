from __future__ import annotations

import csv
import hashlib
import json
import math
import time
import wave
import zipfile
from pathlib import Path

import numpy as np


def _pcm_array(raw: bytes, width: int) -> np.ndarray:
    if width == 1:
        return np.frombuffer(raw, dtype=np.uint8).astype(np.int16) - 128
    if width == 2:
        return np.frombuffer(raw, dtype="<i2")
    if width == 3:
        b = np.frombuffer(raw[: len(raw) // 3 * 3], dtype=np.uint8).reshape(-1, 3).astype(np.int32)
        v = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)
        return np.where(v & (1 << 23), v - (1 << 24), v)
    if width == 4:
        return np.frombuffer(raw[: len(raw) // 4 * 4], dtype="<i4")
    raise ValueError(f"Unsupported PCM sample width: {width}")


def inventory_zip(archive: Path, output_dir: Path, silence_dbfs: float = -40.0, clipping_threshold: float = .999) -> list[dict]:
    """Profile each WAV member in streaming chunks; source archive is read-only."""
    output_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    started = time.perf_counter()
    with zipfile.ZipFile(archive) as zf:
        names = [i for i in zf.infolist() if not i.is_dir()]
        for info in names:
            row: dict = {"file_name": Path(info.filename).name, "archive_path": info.filename,
                         "file_size_bytes": info.file_size, "integrity": "pending", "processing_status": "profile_pending"}
            try:
                blob = zf.read(info)  # bounded to one WAV member; whole multi-hour archive is never loaded
                source_digest = hashlib.sha256(blob).hexdigest()
                pcm_digest = hashlib.sha256()
                with wave.open(__import__("io").BytesIO(blob), "rb") as wav:
                    frames, rate, channels, width = wav.getnframes(), wav.getframerate(), wav.getnchannels(), wav.getsampwidth()
                    duration = frames / rate
                    peak = total = below = clipped = 0
                    sumsq = 0
                    maxval = 2 ** (8 * width - 1) - 1
                    silent_threshold = max(1, int(maxval * 10 ** (silence_dbfs / 20)))
                    while True:
                        raw = wav.readframes(max(1, rate * 5))
                        if not raw:
                            break
                        pcm_digest.update(raw)
                        samples = _pcm_array(raw, width).astype(np.int64, copy=False)
                        if not samples.size:
                            continue
                        total += samples.size
                        peak = max(peak, int(np.max(np.abs(samples))))
                        below += int(np.count_nonzero(np.abs(samples) < silent_threshold))
                        clipped += int(np.count_nonzero(np.abs(samples) >= int(maxval * clipping_threshold)))
                        sumsq += int(np.dot(samples, samples))
                rms = math.sqrt(sumsq / total) / maxval if total and sumsq else 0
                row.update(integrity="ok", processing_status="profiled", duration_s=round(duration, 6), sample_rate_hz=rate, channels=channels,
                           bit_depth=width * 8, encoding="PCM integer", frames=frames,
                           sha256=source_digest, pcm_samples_sha256=pcm_digest.hexdigest(),
                           low_level_sample_pct=round(100 * below / total, 3) if total else None,
                           silence_pct=round(100 * below / total, 3) if total else None,
                           peak_norm=round(peak / maxval, 6) if maxval else None,
                           clipped_pct=round(100 * clipped / total, 6) if total else None,
                           rms_dbfs=round(20 * math.log10(rms), 3) if rms else -120.0,
                           triage_flags=";".join(filter(None, ["high_low_level_fraction" if total and below / total > .5 else "",
                                                                "clipping_samples" if clipped else ""])))
            except Exception as exc:
                row.update(integrity="error", processing_status="profile_failed", error=f"{type(exc).__name__}: {exc}")
            rows.append(row)
    csv_path = output_dir / "dataset_inventory.csv"
    columns = list(dict.fromkeys(k for row in rows for k in row))
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    durations = [r["duration_s"] for r in rows if r.get("integrity") == "ok"]
    good = [r for r in rows if r.get("integrity") == "ok"]
    profile = {
        "source_archive_name": archive.name, "files_seen": len(rows), "files_valid": len(good),
        "files_failed": len(rows) - len(good), "total_duration_s": round(sum(durations), 3),
        "total_duration_h": round(sum(durations) / 3600, 4),
        "shortest": min(good, key=lambda r: r["duration_s"]) if good else None,
        "longest": max(good, key=lambda r: r["duration_s"]) if good else None,
        "sample_rates_hz": sorted({r["sample_rate_hz"] for r in good}),
        "channel_counts": sorted({r["channels"] for r in good}), "bit_depths": sorted({r["bit_depth"] for r in good}),
        "files_over_50pct_low_level": [r["file_name"] for r in good if r.get("silence_pct", 0) > 50],
        "files_with_clipping_samples": [r["file_name"] for r in good if r.get("clipped_pct", 0) > 0],
        "profiling_runtime_s": round(time.perf_counter() - started, 3),
        "interpretation": "Low-level fraction and full-scale samples are triage indicators, not speech, noise, or clipping labels."
    }
    (output_dir / "dataset_profile.json").write_text(json.dumps(profile, indent=2), encoding="utf-8")
    return rows
