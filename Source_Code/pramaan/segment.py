from __future__ import annotations

import hashlib
import json
import time
import wave
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from scipy.signal import resample_poly

from .profile import _pcm_array


def _regions(samples: np.ndarray, rate: int, cfg: dict) -> list[tuple[float, float, float]]:
    frame = max(1, round(rate * cfg["frame_ms"] / 1000))
    hop = max(1, round(rate * cfg["hop_ms"] / 1000))
    if len(samples) < frame:
        starts = np.array([0], dtype=np.int64)
        frames = samples[None, :]
        rms = np.sqrt(np.mean(np.square(frames, dtype=np.float64), axis=1) + 1e-12)
    else:
        starts = np.arange(0, len(samples) - frame + 1, hop, dtype=np.int64)
        windows = np.lib.stride_tricks.sliding_window_view(samples, frame)
        # Bound temporary allocations for 30-minute recordings.
        rms = np.empty(len(starts), dtype=np.float32)
        for first in range(0, len(starts), 32768):
            last = min(first + 32768, len(starts))
            block = windows[first * hop:(last - 1) * hop + 1:hop]
            rms[first:last] = np.sqrt(np.mean(np.square(block, dtype=np.float32), axis=1, dtype=np.float64) + 1e-12)
    db = 20 * np.log10(np.maximum(rms, 1e-8))
    active = db >= cfg["energy_floor_dbfs"]
    ids = np.flatnonzero(active)
    if not len(ids):
        return []
    groups = []
    begin = prev = int(ids[0])
    for idx in ids[1:]:
        idx = int(idx)
        if (idx - prev) * hop / rate > cfg["merge_gap_s"]:
            groups.append((begin, prev))
            begin = idx
        prev = idx
    groups.append((begin, prev))
    found = []
    for first, last in groups:
        start = max(0.0, starts[first] / rate - .08)
        end = min(len(samples) / rate, (starts[last] + frame) / rate + .12)
        if end - start >= cfg["speech_candidate_min_s"]:
            found.append((start, end, float(np.median(db[first:last + 1]))))
    return found


def _channel_profile(pcm: np.ndarray, channels: int, width: int) -> dict | None:
    if channels < 2:
        return None
    data = pcm.reshape(-1, channels)
    stride = max(1, len(data) // 250_000)
    sample = data[::stride].astype(np.float64)
    rms = np.sqrt(np.mean(np.square(sample), axis=0))
    values = {f"channel_{i + 1}_rms_dbfs": round(float(20 * np.log10(max(v, 1e-8))), 2) for i, v in enumerate(rms)}
    corr = float(np.corrcoef(sample[:, 0], sample[:, 1])[0, 1]) if sample.shape[1] == 2 and len(sample) > 1 else None
    values["sampled_channel_correlation"] = round(corr, 4) if corr is not None and np.isfinite(corr) else None
    values["method"] = f"uniform_stride_{stride}_samples"
    values["channel_difference_review"] = bool(corr is not None and np.isfinite(corr) and abs(corr) < .95)
    return values


def _make_segments(blob: bytes, member_name: str, source_hash: str, output_dir: Path, config: dict) -> list[dict]:
    audio_dir = output_dir / "audio"
    with wave.open(__import__("io").BytesIO(blob), "rb") as wav:
        rate, channels, width = wav.getframerate(), wav.getnchannels(), wav.getsampwidth()
        pcm = _pcm_array(wav.readframes(wav.getnframes()), width).astype(np.float32)
    maxval = float(2 ** (width * 8 - 1))
    pcm /= maxval
    channel_profile = _channel_profile(pcm, channels, width)
    mono = pcm.reshape(-1, channels).mean(axis=1) if channels > 1 else pcm
    target = int(config["target_sample_rate_hz"])
    mono = resample_poly(mono, target, rate).astype(np.float32) if target != rate else mono
    regions = _regions(mono, target, config)
    try:
        import soundfile as sf
        write_clip = lambda path, data: sf.write(path, data, target, subtype="PCM_16")
    except ImportError:
        from scipy.io.wavfile import write as wav_write
        write_clip = lambda path, data: wav_write(path, target, np.clip(data * 32767, -32768, 32767).astype(np.int16))
    segments = []
    for start, end, level in regions:
        cursor = start
        while cursor < end - 1e-6:
            stop = min(end, cursor + config["utterance_max_s"])
            a = max(0, int(cursor * target)); b = min(len(mono), int(stop * target))
            if (b - a) / target >= config["utterance_min_s"]:
                sid = f"{Path(member_name).stem}_{int(a):010d}"
                path = audio_dir / f"{sid}.wav"
                write_clip(path, mono[a:b])
                duration = (b - a) / target
                clip = mono[a:b]
                clip_peak = float(np.max(np.abs(clip))) if len(clip) else 0.0
                clip_rms = float(np.sqrt(np.mean(np.square(clip, dtype=np.float64)))) if len(clip) else 0.0
                reasons = ["energy_vad_is_not_human_speech_detection", "no_asr_model_executed", "event_classification_unavailable"]
                if channel_profile and channel_profile["channel_difference_review"]:
                    reasons.append("stereo_channels_differ_and_were_averaged")
                segments.append({
                    "segment_id": sid, "original_file_id": Path(member_name).stem,
                    "source_filename": Path(member_name).name,
                    "audio_path": str(Path("audio") / path.name), "start_s": round(a / target, 3), "end_s": round(b / target, 3),
                    "duration_s": round(duration, 3), "original_sample_rate_hz": rate,
                    "processing_sample_rate_hz": target, "original_channels": channels, "processing_channels": 1,
                    "stereo_channel_profile": channel_profile,
                    "preprocessing_operations": ["decode_pcm", "sample_stereo_channel_differences_before_downmix" if channels > 1 else "retain_mono",
                                                  "downmix_arithmetic_mean" if channels > 1 else "retain_mono",
                                                  f"resample_poly_{rate}_to_{target}" if rate != target else "retain_sample_rate"],
                    "audio_quality": {"rms_dbfs": round(20 * np.log10(max(clip_rms, 1e-8)), 2),
                                      "peak_normalized": round(clip_peak, 6),
                                      "near_full_scale_sample_fraction": round(float(np.mean(np.abs(clip) >= .999)), 6) if len(clip) else 0.0},
                    "speaker_id": None, "speaker_confidence": None, "language": None,
                    "language_confidence": None, "candidate_languages": [], "code_switching": None,
                    "transcript": "", "normalized_transcript": "", "model_outputs": {},
                    "model_agreement": None, "alignment_score": None,
                    "median_frame_dbfs": round(level, 2), "event_type": "unknown_acoustic_activity",
                    "event_subtype": None, "event_confidence": None, "speech_noise_overlap": None,
                    "overlap_flag": None, "review_required": True, "review_reasons": reasons,
                    "review_status": "HUMAN_REVIEW", "human_reviewed": False, "human_verified": False,
                    "source_sha256": source_hash, "pipeline_version": config["pipeline_version"], "asr_model_version": None,
                    "processing_status": "activity_candidate_generated",
                    "processing_timestamp_utc": datetime.now(timezone.utc).isoformat(), "rejection_reasons": []
                })
            cursor = stop
    return segments


def segment_archive(archive: Path, output_dir: Path, filenames: list[str], config: dict) -> list[dict]:
    """Process selected archive members independently and checkpoint each success/failure."""
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "audio").mkdir(exist_ok=True)
    manifest_path = output_dir / "segments.jsonl"
    cache_path = output_dir / "cache.json"
    log_path = output_dir / "processing_events.jsonl"
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    out = []
    def log(event: dict) -> None:
        event["timestamp_utc"] = datetime.now(timezone.utc).isoformat()
        with log_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(event, ensure_ascii=False) + "\n")
    with zipfile.ZipFile(archive) as zf:
        members = {Path(x.filename).name: x for x in zf.infolist() if not x.is_dir()}
        for member_name in filenames:
            started = time.perf_counter()
            match = members.get(member_name)
            if match is None:
                source_hash = None
                error = f"FileNotFoundError: no ZIP member named {member_name}"
                cache[member_name] = {"status": "failed", "error": error, "pipeline_version": config["pipeline_version"],
                                      "segments": [], "processing_runtime_s": round(time.perf_counter() - started, 3)}
                cache_path.write_text(json.dumps(cache, indent=2), encoding="utf-8")
                log({"source_filename": member_name, "status": "failed", "error": error})
                continue
            source_hash = None
            try:
                blob = zf.read(match)
                source_hash = hashlib.sha256(blob).hexdigest()
                cached = cache.get(member_name)
                if (cached and cached.get("sha256") == source_hash
                        and cached.get("pipeline_version") == config["pipeline_version"]
                        and cached.get("status") == "completed"
                        and all((output_dir / s["audio_path"]).is_file() for s in cached["segments"])):
                    out.extend(cached["segments"])
                    log({"source_filename": member_name, "source_sha256": source_hash, "status": "cache_reused",
                         "candidate_count": len(cached["segments"])})
                    continue
                segments = _make_segments(blob, member_name, source_hash, output_dir, config)
                cache[member_name] = {"sha256": source_hash, "pipeline_version": config["pipeline_version"],
                                      "status": "completed", "segments": segments,
                                      "processing_runtime_s": round(time.perf_counter() - started, 3)}
                cache_path.write_text(json.dumps(cache, indent=2), encoding="utf-8")
                out.extend(segments)
                log({"source_filename": member_name, "source_sha256": source_hash, "status": "completed",
                     "candidate_count": len(segments), "processing_runtime_s": cache[member_name]["processing_runtime_s"]})
            except Exception as exc:
                cache[member_name] = {"sha256": source_hash, "pipeline_version": config["pipeline_version"],
                                      "status": "failed", "error": f"{type(exc).__name__}: {exc}", "segments": [],
                                      "processing_runtime_s": round(time.perf_counter() - started, 3)}
                cache_path.write_text(json.dumps(cache, indent=2), encoding="utf-8")
                log({"source_filename": member_name, "source_sha256": source_hash, "status": "failed",
                     "error": cache[member_name]["error"]})
    with manifest_path.open("w", encoding="utf-8") as stream:
        for item in out:
            stream.write(json.dumps(item, ensure_ascii=False) + "\n")
    return out
