# Pramaan | Evidence-Gated Multilingual ASR Curation

Pramaan profiles a supplied WAV archive, creates timestamped audio-activity candidates, and prepares auditable ASR and human-review records. It keeps source audio unchanged and does not treat energetic audio or an ASR transcript as proof of human speech.

## What is implemented

- Inventory/profile and source/member hashing for the 82 supplied WAVs.
- Resumable, per-file energy-based activity segmentation into mono 16 kHz PCM16 candidate WAVs.
- A Gnani Prisma v3 REST adapter and an eight-candidate pilot with persisted raw responses.
- A local pilot-review UI that keeps human decisions and corrections separate from raw model output.
- JSONL/CSV exports, path checks and automated tests.

The segmentation is an energy baseline, not neural VAD. Diarization, source separation, event classification and independent ASR are not implemented/run. The 6,475 candidates are not all verified speech.

Architecture and data-flow diagrams are maintained as Mermaid source in [`docs/diagrams/`](docs/diagrams/). The project is a dataset curation pipeline; it does not train or replace an ASR model.

Reviewer reading order and requirement-by-requirement evidence are in [`START_HERE.md`](START_HERE.md) and [`ASSESSMENT_MAPPING.md`](ASSESSMENT_MAPPING.md).

## Input and observed outputs

The supplied `combined_audio.zip` remains outside this repository. Verified profile: 82 WAVs, 19,827.27 seconds (5.5076 hours), archive SHA-256 `b00847915b6e62a83833b372eca8b52031a21a0e5b80b2e03da75124cacd3403`.

The local baseline generated 6,475 audio-activity candidates from 82/82 recordings; all paths exist and decode. Main decisions are 0 accepted, 6,475 human review, 0 rejected. Full-corpus Prisma requests: 0; the candidates remain review-gated. The separate Prisma pilot has 8 HTTP 200 responses, 7 non-empty transcripts, 1 empty transcript and 0 API failures. The persisted pilot JSONL contains eight saved CORRECT category choices and zero pending choices, including audio_047 and audio_024. The app stores a category and timestamp but no playback event or reviewer identity, so these records cannot independently substantiate listening or verified transcripts. They do not change the main manifest. No WER/CER was calculated; no reference transcripts exist.

## Install

From the project root:

```powershell
python -m pip install -r requirements.txt
```

Core requirements are NumPy, SciPy, Streamlit and Requests. No optional ASR/VAD/diarization/event model is installed by this command.

## Run the pipeline

Put the supplied ZIP at a local path outside the repository. From the project root:

```powershell
Set-Location Source_Code
python -m pramaan profile "C:/data/combined_audio.zip" --out ../Quality_Analysis
python -m pramaan segment "C:/data/combined_audio.zip" --out ../outputs/final_dataset
python -m pramaan pilot ../outputs/final_dataset/segments.jsonl --out ../outputs/final_dataset/asr_pilot --count 8
python -m pramaan export ../outputs/final_dataset/segments.jsonl --out ../outputs/final_dataset
```

The existing pilot responses are already persisted. Do not rerun the pilot unless you intend to spend API quota; it makes external requests. The full-candidate `asr` command is deliberately not part of this default sequence. Review the eight pilot results and verify API quota before authorizing any full batch.

To run a future full Prisma pass after that review, configure `GNANI_API_KEY` in the ignored project-root `.env` and use:

```powershell
Set-Location Source_Code
python -m pramaan asr ../outputs/final_dataset/segments.jsonl
```

The adapter sends short WAV clips to `POST https://api.vachana.ai/stt/v3`, with Prisma v3.0, `language_code=indic-auto`, `format=verbatim`, the `X-API-Key-ID` header and multipart field `audio_file`. It enforces a maximum of 30 seconds and records request IDs/raw responses. No key value belongs in shell history, code or this README.

## Review the pilot

```powershell
python -m streamlit run Source_Code/pilot_review_app.py --server.port 8769
```

Open `http://localhost:8769`. Select each source-linked clip, listen, choose one of CORRECT, PARTIALLY_CORRECT, INCORRECT, NON_SPEECH, UNCLEAR or EMPTY, enter corrections if appropriate, and save. The app writes to `outputs/final_dataset/asr_pilot/pilot_human_review.jsonl` and regenerates `reports/PILOT_HUMAN_REVIEW_REPORT.md`. An empty Prisma result is not automatically NON_SPEECH.

The clean release folder excludes pilot WAVs, raw API responses and generated manifests. The review app needs those local artifacts to display the existing pilot; it is ready to run in this full project workspace, but cannot display private pilot clips from the source-only release copy by itself.

The separate full candidate review UI is `Source_Code/review_app.py`.

## Test

```powershell
Set-Location Source_Code
python -m unittest discover -s tests -v
```

Six tests cover WAV hashing/recovery, timestamp and cache behavior, pilot source mapping, review persistence/report generation, no-key gating and export path validation. They do not measure ASR accuracy or prove clip contents are speech.

## Reports and data

- `reports/Pramaan_Technical_Report.md` and `.pdf`
- `reports/ASR_PILOT_REPORT.md`
- `reports/PILOT_HUMAN_REVIEW_REPORT.md`
- `docs/architecture.md`, `docs/methodology.md`, `docs/data_dictionary.md`, `docs/evaluation.md`, `docs/limitations.md`
- The profile command writes `Quality_Analysis/dataset_inventory.csv` and `dataset_profile.json` locally; generated source inventories are not included in the clean release folder.
- Local generated dataset: `outputs/final_dataset/`
- Safe examples: `examples/` (the metadata and review rows are schema examples; the quality report is the actual aggregate output)
- Shareable package: `submission/Pramaan_Gnani_Assignment_Submission.zip`

Original and derived audio, `.env`, caches and review outputs are excluded from Git. The current local repository has no remote configured. It has not been published.
