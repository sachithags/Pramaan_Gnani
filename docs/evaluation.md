# Evaluation and measured results

## Source and candidate pass

- Original archive: 82 valid WAVs, 19,827.27 seconds (5.5076 hours).
- Archive member hash matched inventory: 82/82.
- Processed source members: 82 succeeded, 0 failed.
- Energy activity candidates: 6,475, each mapped to a source recording and original-relative timestamps.
- Candidate duration distribution: Q1 1.11 s, median 2.07 s, Q3 3.48 s, maximum 15.00 s (linear quartiles over persisted segment durations).
- Candidate WAVs: 6,475 exist and decode; no missing paths.
- Main decisions: 0 accepted, 6,475 human review, 0 rejected.
- Main manifest language labels, diarization and event predictions: 0.

These are activity candidates, not verified speech utterances. RMS-level statistics are not noise, speech or animal labels.

## Prisma pilot

Eight candidates from eight source files were sent to the documented Prisma v3.0 REST endpoint. Persisted results show 8 HTTP 200, 7 non-empty transcripts, 1 empty transcript, 0 API failures and 7 returned language codes. Full-corpus Prisma requests: 0. The 6,475 main candidates remain review-gated. See `../reports/ASR_PILOT_REPORT.md` for request status, source IDs and timestamps. Raw transcript text and detailed corrected records are retained locally and excluded from Git because they are derived from private audio. The 6,475-record main manifest was not changed by pilot requests.

At the current audit, eight saved pilot category choices say CORRECT and none are pending. The records for `audio_047` and `audio_024` preserve their original responses. The app does not log playback or reviewer identity, so these saved values cannot independently establish that each clip was listened to and must not be presented as verified transcripts. They do not change the full-corpus manifest status. No WER/CER was computed; no reference transcript set exists.

## Automated tests

Six `unittest` cases pass in the current workspace. They cover invalid WAV recovery and hashing, short/long segmentation and resume, no-key ASR gating, missing output paths, varied distinct-source pilot selection, and pilot mapping/review persistence/report generation. Tests do not make network calls or establish speech, ASR accuracy, diarization or event-classification accuracy.

## Not measured

No human reference WER/CER, speech precision/recall, code-switch accuracy, diarization metric, event-classification metric, GPU throughput or production-scale runtime is available. The 82.996-second figure is the sum of per-file baseline candidate-processing times on this corpus, not ASR throughput.
