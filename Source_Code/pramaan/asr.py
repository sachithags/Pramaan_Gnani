"""Optional Gnani Prisma REST adapter using the currently documented request schema."""
from __future__ import annotations

import json
import os
import time
import wave
from pathlib import Path

import requests

ENDPOINT = "https://api.vachana.ai/stt/v3"
MODEL = "prisma-v3.0"
ADAPTER_VERSION = "gnani-rest-v1"


def _load_project_env() -> None:
    """Load simple KEY=VALUE entries from the ignored project .env if unset.

    The file is intentionally never logged or copied into exported metadata.
    Existing process environment variables take precedence.
    """
    env_file = Path(__file__).resolve().parents[2] / ".env"
    if not env_file.is_file():
        return
    try:
        for raw in env_file.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, value = line.split("=", 1)
            name, value = name.strip(), value.strip()
            if value[:1] == value[-1:] and value.startswith(("'", '"')):
                value = value[1:-1]
            if name and value:
                os.environ.setdefault(name, value)
    except OSError:
        # Treat unreadable optional credentials as absent; never expose the contents.
        return


class GnaniUnavailable(RuntimeError):
    pass


def transcribe(path: Path, *, api_key: str | None = None, timeout_s: int = 60, retries: int = 3) -> dict:
    """Send a <=30 s WAV to the documented REST endpoint; return raw response and timing."""
    _load_project_env()
    key = api_key or os.getenv("GNANI_API_KEY")
    if not key:
        raise GnaniUnavailable("GNANI_API_KEY is not configured; no audio was transmitted.")
    with wave.open(str(path), "rb") as wav:
        duration = wav.getnframes() / wav.getframerate()
    if duration > 30.0:
        raise ValueError(f"Gnani REST accepts at most 30 seconds; got {duration:.3f}s")
    last_error: Exception | None = None
    for attempt in range(retries + 1):
        started = time.perf_counter()
        try:
            with path.open("rb") as stream:
                response = requests.post(
                    ENDPOINT,
                    headers={"X-API-Key-ID": key},
                    files={"audio_file": (path.name, stream, "audio/wav")},
                    data={"model": MODEL, "language_code": "indic-auto", "format": "verbatim"},
                    timeout=timeout_s,
                )
            try:
                body = response.json()
            except ValueError as exc:
                raise RuntimeError(f"Gnani returned non-JSON HTTP {response.status_code}") from exc
            if response.status_code == 429 or response.status_code >= 500:
                if attempt < retries:
                    retry_after = response.headers.get("Retry-After")
                    delay = min(30.0, float(retry_after)) if retry_after and retry_after.isdigit() else min(8.0, 2.0 ** attempt)
                    time.sleep(delay)
                    continue
            if not response.ok or body.get("success") is False:
                detail = json.dumps(body.get("error", body), ensure_ascii=False)
                raise RuntimeError(f"Gnani HTTP {response.status_code}: {detail.replace(key, '[REDACTED]')}")
            if not isinstance(body.get("transcript"), str):
                raise RuntimeError("Gnani response did not include transcript text")
            return {"adapter": ADAPTER_VERSION, "http_status": response.status_code,
                    "request_endpoint": ENDPOINT, "request_model": MODEL,
                    "request_format": "verbatim", "request_language_code": "indic-auto",
                    "response": body, "adapter_elapsed_s": round(time.perf_counter() - started, 3)}
        except (requests.Timeout, requests.ConnectionError) as exc:
            last_error = exc
            if attempt < retries:
                time.sleep(min(8.0, 2.0 ** attempt))
                continue
        except Exception:
            raise
    detail = str(last_error).replace(key, "[REDACTED]") if last_error else "unknown transport error"
    raise RuntimeError(f"Gnani request failed after {retries + 1} attempts: {detail}")


def transcribe_manifest(manifest: Path, *, output_path: Path | None = None, limit: int | None = None) -> dict:
    """Checkpoint the manifest after each completed/failed request for restartability."""
    _load_project_env()
    output_path = output_path or manifest
    rows = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines() if line.strip()]
    checkpoint = output_path.with_name(output_path.stem + "_asr_checkpoint.jsonl")
    prior = {}
    if checkpoint.exists():
        for line in checkpoint.read_text(encoding="utf-8").splitlines():
            if line.strip():
                record = json.loads(line)
                prior[record["segment_id"]] = record
    by_id = {r["segment_id"]: r for r in rows}
    for sid, record in prior.items():
        if sid in by_id:
            by_id[sid].setdefault("model_outputs", {})["gnani_prisma_v3"] = record["model_output"]
            if record["model_output"].get("status") == "completed":
                response = record["model_output"]["raw_response"]
                by_id[sid]["transcript"] = response["transcript"]
                by_id[sid]["asr_model_version"] = MODEL
                by_id[sid]["candidate_languages"] = [response["detected_language_code"]] if response.get("detected_language_code") else []
    stats = {"model": MODEL, "attempted": 0, "transcribed": 0, "failed": 0, "skipped": 0, "blocked": 0}
    targets = rows[:limit] if limit is not None else rows
    if not os.getenv("GNANI_API_KEY"):
        for row in targets:
            if row.get("model_outputs", {}).get("gnani_prisma_v3", {}).get("status") == "completed":
                stats["skipped"] += 1
                continue
            row.setdefault("model_outputs", {})["gnani_prisma_v3"] = {
                "status": "blocked", "reason": "GNANI_API_KEY is not configured; no audio was transmitted."}
            if "asr_not_run_missing_gnani_credentials" not in row.setdefault("review_reasons", []):
                row["review_reasons"].append("asr_not_run_missing_gnani_credentials")
            stats["blocked"] += 1
        with output_path.open("w", encoding="utf-8") as stream:
            for record in rows:
                stream.write(json.dumps(record, ensure_ascii=False) + "\n")
        return stats
    for row in targets:
        if row.get("model_outputs", {}).get("gnani_prisma_v3", {}).get("status") == "completed":
            stats["skipped"] += 1
            continue
        if prior.get(row["segment_id"], {}).get("model_output", {}).get("status") == "completed":
            stats["skipped"] += 1
            continue
        stats["attempted"] += 1
        clip = manifest.parent / row["audio_path"]
        try:
            result = transcribe(clip)
            response = result["response"]
            output = {
                "status": "completed", "model": response.get("model", MODEL),
                "adapter_version": ADAPTER_VERSION, "verbatim": response["transcript"],
                "http_status": result.get("http_status"),
                "detected_language_code": response.get("detected_language_code"),
                "truncated": response.get("truncated", False), "request_id": response.get("request_id"),
                "processing_time_s": response.get("processing_time"), "raw_response": response,
                "adapter_elapsed_s": result["adapter_elapsed_s"]}
            row.setdefault("model_outputs", {})["gnani_prisma_v3"] = output
            row["transcript"] = response["transcript"]
            row["asr_model_version"] = MODEL
            if response.get("detected_language_code"):
                row["candidate_languages"] = [response["detected_language_code"]]
            row.setdefault("review_reasons", []).append("gnani_output_requires_human_and_event_validation")
            stats["transcribed"] += 1
        except GnaniUnavailable as exc:
            stats["failed"] += 1
            row.setdefault("model_outputs", {})["gnani_prisma_v3"] = {"status": "blocked", "reason": str(exc)}
            row.setdefault("review_reasons", []).append("asr_not_run_missing_gnani_credentials")
        except Exception as exc:
            stats["failed"] += 1
            row.setdefault("model_outputs", {})["gnani_prisma_v3"] = {"status": "failed", "error": f"{type(exc).__name__}: {exc}"}
            row.setdefault("review_reasons", []).append("gnani_request_failed")
        record = {"segment_id": row["segment_id"], "model_output": row["model_outputs"]["gnani_prisma_v3"]}
        with checkpoint.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")
        prior[row["segment_id"]] = record
    with output_path.open("w", encoding="utf-8") as stream:
        for record in rows:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")
    return stats
