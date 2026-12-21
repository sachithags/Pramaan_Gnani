# Architecture

Pramaan is a local Python pipeline with a separate call to Gnani Prisma for short, selected pilot clips. The local processing pass and pilot ASR run are separate: the full candidate manifest contains 6,475 activity candidates, while eight pilot results live under `outputs/final_dataset/asr_pilot/`.

## Current component responsibilities

- `pramaan.profile`: lists WAV ZIP members, validates headers, hashes source members and decoded samples, and records signal-level profile statistics.
- `pramaan.segment`: reads one WAV member at a time, inspects stereo channel differences, converts a processing copy to mono 16 kHz PCM16, applies an energy threshold, and saves timestamped candidate clips with per-file caching.
- `pramaan.asr`: loads the ignored project `.env`, validates the Gnani REST clip limit, sends Prisma v3 multipart requests, retries timeouts/429/5xx, and keeps raw responses in per-segment checkpoints.
- `pramaan.pilot`: selects up to ten distinct-source candidates by measured duration, RMS and stereo metadata, then writes request and raw-response records. It is not streaming ASR.
- `pramaan.pilot_review`: checks pilot provenance against the main manifest and clip headers, atomically upserts human reviews, and regenerates category counts and corrected records.
- `pramaan.export`: validates clip paths and writes metadata/decision exports. It does not treat a transcript as correct merely because it is non-empty.
- `pilot_review_app.py`: local Streamlit UI for the eight pilot records. `review_app.py` is the separate full candidate review UI.

## Data flow

See [end-to-end architecture](diagrams/architecture.mmd), [decision flow](diagrams/decision_flow.mmd), [lineage](diagrams/data_lineage.mmd), and [runtime view](diagrams/runtime.mmd).

The current candidate generation is energy-based activity detection. It can return animal sounds, music, machinery and other energetic events. Human speech, language, speaker turns, overlap and sound-event classes are not established by that stage. The only executed ASR so far is the eight-clip Prisma REST pilot. Diarization, source separation, YAMNet/PANNs event classification and independent ASR are not implemented or run.

## Outputs and persistence

The main export and caches are generated locally under `outputs/final_dataset/`. They remain outside Git because they include derived audio. Pilot request outputs and human review are separate from the main manifest. `pilot_human_review.jsonl` stores the Prisma raw response alongside, but separately from, the human category and corrections.
