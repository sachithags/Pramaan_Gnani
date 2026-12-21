# Data dictionary

The full candidate records are in `outputs/final_dataset/segments.jsonl` and the exported `metadata.jsonl`/`metadata.csv`. The pilot records are separate under `outputs/final_dataset/asr_pilot/`. All timestamps are seconds relative to the original source recording.

## Main segment fields

| Field | Meaning |
|---|---|
| `segment_id` | Stable candidate identifier derived from source stem and processing-sample offset |
| `original_file_id`, `source_filename` | Source recording stem and WAV member filename |
| `source_sha256` | SHA-256 of the original archive member bytes |
| `audio_path` | Relative path to the generated mono PCM16 candidate WAV |
| `start_s`, `end_s`, `duration_s` | Original-recording-relative interval and its duration |
| `original_sample_rate_hz`, `original_channels` | Source WAV rate and channel count |
| `processing_sample_rate_hz`, `processing_channels` | Candidate WAV rate and channel count (currently 16 kHz, mono) |
| `preprocessing_operations` | Decode, channel handling and resampling actions actually recorded |
| `audio_quality` | Candidate RMS dBFS, peak and near-full-scale sample fraction; not semantic labels |
| `speaker_id`, `speaker_confidence` | Null because diarization has not run |
| `language`, `language_confidence`, `candidate_languages`, `code_switching` | Null/empty for the main manifest; pilot API language output is retained separately |
| `transcript`, `normalized_transcript` | Blank in main manifest because the full candidate set has not run ASR |
| `model_outputs` | Per-model status/output; existing blocked statuses reflect the earlier no-key run |
| `model_agreement`, `alignment_score` | Null; independent ASR/alignment has not run |
| `event_type`, `event_subtype`, `event_confidence` | `unknown_acoustic_activity`/null; no event classifier ran |
| `speech_noise_overlap`, `overlap_flag` | Null/unknown; overlap is not inferred by energy segmentation |
| `review_required`, `review_reasons` | Evidence gate and explanations for human review |
| `review_status` | `HUMAN_REVIEW` for all 6,475 candidates; none auto-accepted |
| `human_reviewed`, `human_verified` | Separate human-review and human-confirmation flags; both false in the main candidate manifest |
| `pipeline_version`, `processing_status`, `processing_timestamp_utc` | Processing provenance |
| `rejection_reasons` | Empty for candidates; rejection is not inferred from low energy |

## Pilot review fields

Each `pilot_human_review.jsonl` record includes segment/source IDs, hash, path, timestamps, `review_category`, original Prisma model/language/transcript/status/request ID/raw response, `corrected_transcript`, `corrected_language`, `human_reviewed`, and review timestamp/provenance when provided. Here `human_reviewed` indicates that a category choice was saved; the app records neither playback events nor reviewer identity. It cannot independently establish that audio was listened to. Corrections do not overwrite the raw response.

## Status meanings

- `CORRECT`: saved category choice stating that Prisma text matches audible speech.
- `PARTIALLY_CORRECT`: saved category choice stating some words are wrong or missing.
- `INCORRECT`: saved category choice stating that text does not match.
- `NON_SPEECH`: saved category choice stating that no usable human speech is audible.
- `UNCLEAR`: a human reviewer cannot confidently judge.
- `EMPTY`: Prisma returned an empty string; this does not establish non-speech.
- Main dataset `HUMAN_REVIEW`: candidate has not been proven suitable for automatic inclusion.

Eight saved pilot choices currently say `CORRECT`, with zero pending choices. They are persisted choices, not independently verified transcripts.
