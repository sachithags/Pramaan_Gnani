# Prisma v3.0 Pilot Results

Run date: 2026-12-21. This pilot used the existing verified candidate clips and the configured project-root `.env`. The credential value is not recorded in this report or result files.

## Request and response summary

Dataset context: 82 source WAVs totaling 19,827.27 seconds (5.5076 hours) produced 6,475 audio-activity candidates with zero source-processing failures. The full candidate set remains review-gated; full-corpus Prisma requests: **0**.

- Requests attempted: **8**
- HTTP 200 responses: **8**
- Non-empty transcripts: **7**
- Empty transcript responses: **1**
- Failed requests: **0**
- Returned model: `prisma-v3.0` for all non-empty outputs
- Returned language codes: 7; no code on the empty output
- Clip length range: 0.90–15.00 seconds; all below Gnani's 30-second REST maximum
- Average API-reported processing time: 0.228 seconds across all 8 responses
- Credentials found in pilot output files: **0** (checked without printing the credential)

The sample was deterministic and varied by measured duration, RMS level, and stereo source, with one distinct source file per request. These criteria do not establish human speech, noise, language, code-switching, or animal content. No buffalo/environment event example was confirmed. Every request sent the corresponding real extracted WAV identified below. Original-relative timestamps and source hashes are retained in `outputs/final_dataset/asr_pilot/selection.json` and each response record.

## Actual model outputs

| Source / segment | Time | Status | Language returned | Transcript | API processing time |
|---|---:|---|---|---|---:|
| `audio_008` / `audio_008_0006764160` (candidate audio not bundled; source-relative time is recorded) | 422.760–423.660 s | HTTP 200, non-empty | `hi-IN` | Preserved in local raw response | 0.215 s |
| `audio_001` / `audio_001_0005021120` (candidate audio not bundled; source-relative time is recorded) | 313.820–316.020 s | HTTP 200, non-empty | `kn-IN` | Preserved in local raw response | 0.171 s |
| `audio_011` / `audio_011_0007906080` (candidate audio not bundled; source-relative time is recorded) | 494.130–498.630 s | HTTP 200, non-empty | `ta-IN` | Preserved in local raw response | 0.217 s |
| `audio_010` / `audio_010_0005817920` (candidate audio not bundled; source-relative time is recorded) | 363.620–378.620 s | HTTP 200, non-empty | `gu-IN` | Preserved in local raw response | 0.440 s |
| `audio_023` / `audio_023_0015677599` (candidate audio not bundled; source-relative time is recorded) | 979.850–980.990 s | HTTP 200, empty | none | Empty string returned | 0.103 s |
| `audio_047` / `audio_047_0000000000` (candidate audio not bundled; source-relative time is recorded) | 0.000–3.696 s | HTTP 200, non-empty | `ta-IN` | Preserved in local raw response | 0.397 s |
| `audio_024` / `audio_024_0002047360` (candidate audio not bundled; source-relative time is recorded) | 127.960–130.950 s | HTTP 200, non-empty | `hi-IN` | Preserved in local raw response | 0.117 s |
| `audio_017` / `audio_017_0004967360` (candidate audio not bundled; source-relative time is recorded) | 310.460–313.460 s | HTTP 200, non-empty | `kn-IN` | Preserved in local raw response | 0.165 s |

The language values above are API-returned fields, not independently verified language annotations. Transcript text is retained in the local raw responses and human-review records, which are excluded from Git because they contain private audio-derived content. All eight pilot candidates currently have persisted `CORRECT` category choices, including `audio_024` and `audio_047`; none are pending. The app does not log playback events or reviewer identity, so the saved choices cannot independently substantiate that each clip was listened to. They are not an independent accuracy evaluation. These pilot review categories do not change the main manifest's 0 accepted / 6,475 human-review / 0 rejected counts. An empty result is preserved as empty, not guessed or automatically called non-speech. WER/CER is unavailable without a reference set.

## Adapter and output checks

The adapter loaded the configured key without printing it, used the documented `X-API-Key-ID` header and multipart request fields, and retained HTTP status, model, transcript, detected-language field, request ID, API processing time, and raw JSON response. All eight referenced clip paths existed and decoded to the recorded duration. All response records map to the selected segment IDs and source hashes. A search of pilot output files found no copy of the configured credential.

The full 6,475-candidate manifest was not submitted or modified by this pilot. Its earlier `blocked` entries remain unchanged. The resumable pilot artifacts are in `outputs/final_dataset/asr_pilot/` and are intentionally local-only.

## Decision

Prisma REST connectivity, authentication, and response parsing succeeded for this pilot. This demonstrates that the adapter can transcribe some actual candidate audio, but it does not establish transcript accuracy or prove that all activity candidates contain speech. **The full-corpus request has not been started**; user review of the pilot is the gate before scaling.
