# Start here — Pramaan

Pramaan is a dataset curation pipeline. It profiles audio, generates timestamped **audio-activity candidates**, calls Gnani Prisma for a small separate pilot, and keeps uncertain results behind a review gate. An activity candidate is not proof of human speech.

## Recommended reading order

1. [`README.md`](README.md) — project overview and quick start.
2. [`reports/Pramaan_Technical_Report.pdf`](reports/Pramaan_Technical_Report.pdf) — full technical explanation.
3. [`docs/architecture.md`](docs/architecture.md) — system architecture.
4. [`docs/methodology.md`](docs/methodology.md) — design choices and trade-offs.
5. [`docs/evaluation.md`](docs/evaluation.md) — measured results and Prisma pilot.
6. [`docs/data_dictionary.md`](docs/data_dictionary.md) — metadata fields and statuses.
7. [`docs/limitations.md`](docs/limitations.md) — what is not implemented.
8. `Source_Code/` — implementation and tests.

For direct requirement coverage, see [`ASSESSMENT_MAPPING.md`](ASSESSMENT_MAPPING.md).

## Results at a glance

- Source: 82 WAV recordings, 19,827.27 seconds (5.5076 hours); zero source-processing failures.
- Full-corpus baseline: 6,475 audio-activity candidates. All remain `HUMAN_REVIEW`; zero full-corpus Prisma requests were made.
- Separate Prisma pilot: eight requests, eight HTTP 200 responses, seven non-empty responses, one empty response, zero API failures, and seven returned language codes.
- Persisted pilot choices: eight `CORRECT`, zero pending. The app stores category choices and timestamps, but does not record playback events or reviewer identity. The saved categories therefore cannot independently establish listening or verified transcript accuracy. See the methods and limitations documents.
- No WER/CER, speech accuracy, language accuracy, diarization, source-separation, animal-classification or streaming results are claimed.

## Run locally

Install from the package root with `python -m pip install -r requirements.txt`. The safe profile/segment/export commands are in README. The pilot-review UI requires the local candidate WAVs and pilot result JSON, which are intentionally excluded from this sanitized package; it cannot play the private clips from this ZIP alone. The app is local-only, not a public demo.

## Included and excluded

Included: README, Python source and tests, requirements and `.env.example`, documentation and Mermaid diagrams, technical report PDF/Markdown, sanitized pilot status report, source verification report, and illustrative sample metadata/review/quality/processing files.

Excluded: original archive, all candidate WAVs, `.env` and credentials, raw Prisma response files, the private pilot review JSONL and transcript-bearing generated review report, full local manifests/caches, and temporary files. This protects source data and credentials. The ZIP does not contain playable audio.
