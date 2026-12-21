# Pramaan implementation audit

Audit date: 21 December 2026. Scope: the delivered `Pramaan_Gnani_Assignment` folder, `combined_audio.zip`, Python environment, and previous execution artifacts. No source recording was modified.

## Current-state addendum

This audit includes a historical pre-pilot snapshot. The statements below supersede its earlier no-credential / zero-Prisma-request counts: a separate Prisma pilot subsequently completed with 8 HTTP 200 responses, 7 non-empty outputs, 1 empty output and 0 API failures. Seven responses returned language codes. Full-corpus Prisma requests remain 0, and all 6,475 main-manifest candidates remain `HUMAN_REVIEW`. The persisted pilot JSONL has 8 saved `CORRECT` category choices and 0 pending; because the app records neither playback events nor reviewer identity, these choices do not independently substantiate listening or transcript accuracy. See `../reports/ASR_PILOT_REPORT.md` and `../docs/evaluation.md` for the current evidence.

## Verified prior claims

| Previous claim | Audit result |
|---|---|
| ZIP has 82 valid WAVs | Verified. The supplied ZIP passes CRC validation and has 82 readable WAV members. |
| Total duration is about 5.5076 hours | Verified from WAV frame counts: 19,827.27 s (5.5076 h). |
| Rates are 16/44.1/48 kHz; channels mono/stereo; PCM 16/24 bit | Verified: 61/6/15 files by rate, 77/5 by channel count, 81/1 by bit depth. |
| Four files were candidate-segmented | Verified in `Sample_Dataset/cache.json`, inventory, and `segments.jsonl`: 017, 042, 063, 075. |
| Those four yielded 1,110 candidates | Verified. Every row is `HUMAN_REVIEW`, blank transcript, and unknown acoustic event. These are energy candidates, not verified speech. |
| All candidate audio paths exist | Verified: 1,110/1,110, using portable paths relative to `Sample_Dataset/`. ZIP validation also found all candidate audio entries. |
| Previous Pramaan source was absent at initial audit | Consistent with initial workspace inventory; the delivered package was subsequently created in this task. |
| Four files show clipping | Stale/misleading README wording. The current profile flags 14 files with at least one sample >=99.9% full scale. A stricter >0.01% clipped-sample rate would be a different rule and was not the current profile threshold. |
| Streamlit review app works | Process startup succeeds using `python -m streamlit`; a local HTTP probe timed out in the restricted environment. Interactive browser workflow was not fully exercised. |
| Existing report is valid and evidence based | The three-page PDF renders cleanly and states model limitations; report, CSV, profile, and exports exist. The PDF is a concise report, and the Markdown report requested in this follow-up is not yet present. |

## Implemented and reusable

- `Source_Code/pramaan/profile.py`: streaming five-second PCM profile of WAV members, SHA-256, duration/rate/channels/width, RMS, low-level fraction, near-full-scale sample fraction, inventory CSV, profile JSON.
- `Source_Code/pramaan/segment.py`: archive-member decoding, mono mixdown, polyphase resampling to 16 kHz, frame RMS threshold candidates, WAV clip export, per-file content-hash/version cache. File-level cache survives a restart and the four-file cached rerun returned 1,110 candidates.
- `Source_Code/pramaan/export.py`: JSONL/CSV outputs and audio-path checks.
- `Source_Code/review_app.py`: candidate audio, waveform preview, transcript/language/speaker fields, decision controls, JSONL export. It starts through the Python module entry point.
- `Source_Code/config.json`, `.env.example`, `requirements.txt`, README, references/limitations, profile artifacts, and report PDF are present.

## Partial or incorrectly implemented

- Segmentation is RMS activity detection, not Silero/WebRTC/neural speech detection. A buffalo bellow, music, machinery, or human speech can all activate it. The `event_type` intentionally remains `unknown_acoustic_activity`.
- `chunk_target_s` and `chunk_overlap_s` are configured but unused. Long source members are read into memory as a whole before frame scoring. Clip boundaries are capped every 15 seconds; this is not ASR chunking or natural utterance splitting.
- Five-second profiling is streaming, but member SHA-256 and selected member decode require a full member pass. Cache manifests are rewritten only after the requested set finishes; per-file cache entries are saved as each file completes.
- Stereo is averaged to mono without comparing channels or preserving channel-specific differences. No preprocessing operation log beyond rates/metadata is exported.
- The review app previously saved `reviewed_decisions.jsonl`, but exporter output ignored it. This prevented reviewer decisions from reaching final JSONL/CSV and is being fixed in this implementation phase.
- The app previously lacked reviewer identity, timestamp, and a non-speech event annotation control. The original full recording is not playable from the current UI; only derived clips are.
- `quality_report.json` contains honest null accuracy metrics but limited per-file status, event, language, and processing-failure details. No segment-level validation score exists.
- Existing inventory reports near-full-scale counts, not a validated count of audible distortion. Its low-level fraction is not a labelled silence duration. SNR is not estimated.

## Remaining missing or blocked

- A genuine model-based speech VAD, actual ASR output, recording/segment language identification, speaker diarization, overlap detector, event classifier, source separation, independently aligned transcript validation, calibrated decision thresholds, and reference-based WER/CER.
- GitHub CLI/authentication and a remote. No public repository was created. The package ZIP excludes the original source archive; `.gitignore` excludes generated audio and caches from Git.

## Environment blockers verified

- Python 3.13; NumPy, SciPy, pandas, Matplotlib, TensorFlow CPU, PyTorch CPU, and Streamlit are present.
- `torch.cuda.is_available()` is false. No GPU is exposed.
- SoundFile, librosa, WebRTC VAD, Silero package/weights, faster-whisper, Whisper, Transformers, ONNX Runtime, pyannote, PANNs, and Hugging Face Hub are not importable.
- `ffmpeg`/`ffprobe` are not on PATH. PyPI install of SoundFile failed because DNS/PyPI could not be reached.
- `GNANI_API_KEY`, `HF_TOKEN`, and `PYANNOTEAI_API_KEY` are absent. No Gnani or Hugging Face request was made.
- Git is installed, but this directory is not a Git repository. GitHub CLI (`gh`) is absent; no remote publication can be verified.

## Reuse/replace decisions

- Reuse the streaming WAV profiler, content hashes, basic resampler, portable clip export, review UI foundation, inventory/profile, and conservative review gate.
- Replace or clearly isolate RMS-only candidate segmentation once a cached or installable speech VAD is available. Do not rename current activity candidates as speech.
- The exporter now merges persisted human decisions before generating final dataset files.
- Add official Gnani REST integration only with the documented schema and credential. Official REST accepts a clip up to 30 s; the source long recordings must be segmented. Official batch is also documented, but requires credentials and has its own upload/file limits.
- Use a pretrained sound-event model only if code and weights are locally available or can be installed; otherwise retain event uncertainty and do not infer buffalo.

## Final implementation pass results

- Profiled and candidate-processed all 82 source WAVs. Inventory hashes the complete WAV member and separately hashes decoded PCM.
- Full pass generated 6,475 activity-candidate WAVs with 0 file failures; the final per-file runtime sum is 82.996 seconds. A cache rerun rehashed the archive and reused 82/82 completed file entries, reproducing 6,475 candidates.
- Exported `outputs/final_dataset/`: 6,475 metadata records and clips, all 6,475 paths present; 0 accepted, 6,475 review, 0 rejected. Prisma: 0 requests and 6,475 blocked for absent credentials; 0 language-labelled, diarized, or event-predicted segments.
- Added tests and ran `python -m unittest discover -s tests -v`: 4 tests passed, covering invalid audio, profile hashes, short and long segments, timestamp preservation, stereo inspection, cache resume, no-key ASR blocking, reviewer merge, and missing paths.
- Added a Markdown technical report, updated PDF, implementation audit, architecture/data-flow flowchart, structured event log, local Git hygiene rules, reviewer identity/time capture, original-context player, and decision merge on export.
- Streamlit process startup succeeds through `python -m streamlit`. The sandboxed localhost HTTP probe timed out, so the interactive UI was not fully browser-verified.
- The current Gnani REST schema is documented and an adapter is implemented. The environment still has no `GNANI_API_KEY`, pretrained event/VAD/diarization/ASR weights, CUDA device, FFmpeg, or package network access. Thus the full dataset has activity candidates, not transcripts or confirmed speech. Buffalo remains unknown.
- A local Git repository is initialized on `main` with one clean root commit; audio output and caches are ignored. No remote is configured. GitHub CLI is absent, so no public URL is claimed.
