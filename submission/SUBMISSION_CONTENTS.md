# Pramaan submission package contents

The sanitized ZIP contains 43 files: 6 root-level project/setup documents, 13 source and test files under `Source_Code/`, 13 documentation/diagram files, 5 illustrative examples, 5 report files, and this contents manifest. It contains no nested ZIP files or audio entries.

## Included

- Project README, dependency requirements, `.env.example`, source modules and automated tests.
- `START_HERE.md` reviewer guide and `ASSESSMENT_MAPPING.md` requirement/evidence map.
- Architecture, methodology, data dictionary, measured evaluation, limitations and Mermaid diagrams.
- Technical report in Markdown and PDF, sanitized Prisma pilot status report, source verification, implementation audit, environment report and references.
- Clearly marked illustrative metadata, pending review, quality-report and processing-manifest examples.

## Excluded

- `.env`, API credentials and local Streamlit secrets.
- Original archive and every original or derived audio clip, including all 6,475 candidate WAVs and the older 1,110-clip baseline.
- Main local 6,475-row manifests and caches. The report gives their measured aggregate results; small schema examples are included instead.
- Generated source inventory/profile tables. Their aggregate measurements and verification are documented in the report; the generated tables are not part of this source-only submission package.
- Raw Prisma response JSON, private transcript text and `pilot_human_review.jsonl`. The submission report gives request counts and review counts only.
- Generated local pilot review report, listening excerpts, temporary files and pre-existing large project ZIP.

The local project retains the complete outputs. This archive is a source-and-evidence submission package, not a copy of the private dataset. It contains no bundled audio, so example audio paths are null and the full manifest's local audio references are not represented as present in this archive.

The Streamlit pilot-review app is included as source code, but it requires the local pilot results and candidate WAVs to display clips. Those private runtime artifacts are deliberately absent from this shareable package.

## Verified results represented here

- 82 source WAV files; 19,827.27 seconds (5.5076 hours).
- 6,475 audio-activity candidates generated, with 0 source-processing failures; these are not all verified speech.
- Candidate duration Q1 1.11 s, median 2.07 s, Q3 3.48 s, maximum 15.00 s.
- Full-corpus Prisma requests: 0. Eight-candidate pilot: 8 HTTP 200, 7 non-empty, 1 empty, 0 failures, 7 returned language codes.
- Current persisted pilot JSONL: 8 saved CORRECT category choices, 0 pending, including `audio_047` and `audio_024`. The app records no playback events or reviewer identity, so the choices are not independently substantiated listening or verified transcripts; they are not main-manifest ACCEPT labels.
- No WER/CER, speaker diarization or sound-event classification results are claimed.
