# Pramaan: Evidence-Gated Multilingual ASR Dataset Curation Pipeline

**Technical report | Gnani AI assignment | 21 December 2026**

## Executive summary

Pramaan now profiles and processes the complete supplied archive into reproducible audio activity candidates with source traceability, portable paths, per-file caching, per-file structured logs, stereo inspection, an optional official Gnani REST adapter, a persisted human-review flow, and validated exports. The source ZIP contains 82 valid WAV files totaling 19,827.27 seconds (5.5076 hours). The full baseline pass generated 6,475 short audio activity candidates from all 82 files, with zero source-processing failures. The final dataset contains 6,475 segment WAVs and 6,475 `HUMAN_REVIEW` records; every relative audio path was checked.

The full corpus has not been transcribed. A separate eight-candidate Prisma pilot returned seven non-empty transcripts and one empty response (all HTTP 200). All eight pilot items currently have persisted CORRECT category choices, including audio_047 and audio_024; none are pending. The app logs neither playback events nor reviewer identity, so these choices cannot independently establish listening or verified transcripts. They remain separate from the main manifest. Pilot decisions stay separate from the 6,475-row manifest. Diarization, overlap detection, and sound-event classification remain unrun. RMS candidates can include buffalo calls, speech, music, and machinery; no transcript accuracy or animal/buffalo event is claimed.

## 1. Problem statement

Build a multilingual curation system that preserves useful speech in noisy recordings while preventing VAD or ASR from converting non-speech into trusted training text. Acoustic activity, human speech, language, speaker, and transcript are distinct labels that need separate evidence. In particular, an animal bellow may activate VAD. A buffalo label requires an explicit supported event class and validation; no amplitude threshold can establish that identity.

## 2. Dataset overview and audit

`combined_audio.zip` is a valid archive with 82 WAV members and no CRC or decode failures. Whole-member SHA-256 and PCM-sample SHA-256 are included in the inventory. The original ZIP was read only and is not included in the project ZIP or final dataset.

| Inventory measure | Observed |
|---|---:|
| Files profiled | 82 / 82 |
| Total audio | 19,827.27 s (5.5076 h) |
| Shortest | audio_075.wav, 0.352 s |
| Longest | audio_017.wav, 1,870.761 s (31m 10.8s) |
| Sample rates | 16 kHz: 61; 44.1 kHz: 6; 48 kHz: 15 |
| Channels | Mono: 77; stereo: 5 |
| PCM width | 16-bit: 81; 24-bit: 1 |
| Files with >50% samples below -40 dBFS | 21 |
| Files with samples >=99.9% full scale | 14 |

The low-level measure is a sample-level screening proportion, not a human-annotated silence duration. Near-full-scale counts are indicators, not proof of audible distortion. RMS dBFS is not SNR; there is no noise-only reference. Full fields and both checksums are in `Quality_Analysis/dataset_inventory.csv` and `dataset_profile.json`.

## 3. Existing system audit

The separate `IMPLEMENTATION_AUDIT.md` records the baseline's verified claims and defects. The initial four-file candidate run (audio_017, 042, 063, 075) yielded 1,110 rows, all review-gated. The old package had no speech VAD, ASR, LID, diarization, event classifier, automated tests, or all-file processing. It also had stale README clipping wording and an exporter that did not merge saved reviews. This pass fixes review merging, adds tests, uses complete source-member hashes, inspects stereo channel differences, records file status/logs, and processes all 82 files. Activity candidates remain explicitly named as such.

## 4. Architecture and workflow

```mermaid
flowchart LR
  A[Original ZIP read only] --> B[WAV integrity, metadata and hashes]
  B --> C[Per-file PCM profile and quality indicators]
  C --> D[Version and hash keyed file cache]
  D --> E[Mono 16 kHz processing copy]
  E --> F[RMS activity candidate segmentation]
  F --> G[Individual WAV clips and source timestamps]
  G --> H{Independent event, ASR, language and speaker evidence?}
  H -->|Models unavailable here| I[HUMAN_REVIEW with explicit reasons]
  H -->|Future enabled models| J[Hard checks and disagreement review]
  I --> K[Streamlit review and saved decisions]
  J --> K
  K --> L[Path validated JSONL, CSV and reports]
```

Data flow is per source member. Profile reads PCM in bounded blocks. Segmentation reads one WAV member at a time, computes frame scores in bounded blocks, writes individual candidate audio, and saves its cache entry immediately. The pipeline log records success, failure, or cache reuse for each file. Prisma's REST limit is 30 seconds per clip; its adapter also rejects longer files. The 31-minute source is never submitted as one REST request.

## 5. Technology selection and environment

The runtime has Python 3.13, NumPy, SciPy, requests, TensorFlow CPU, PyTorch CPU, Streamlit, and no CUDA device. No model weights for YAMNet, Silero, Whisper, pyannote, PANNs, or Omnilingual were found in the checked local caches. `ffmpeg`/`ffprobe` are absent. SoundFile and the model packages are not installed; DNS/PyPI access failed when a small SoundFile install was attempted.

Gnani Prisma v3.0 is the primary recognizer integration because its published API supports automatic Indic language detection and code-mixed output. The current REST contract is `POST https://api.vachana.ai/stt/v3`, header `X-API-Key-ID`, multipart `audio_file`, `model=prisma-v3.0`, `language_code=indic-auto`, and a maximum clip duration of 30 seconds. The response includes `transcript`, `model`, and where available `detected_language_code` and `truncated`. An eight-candidate pilot successfully reached the API; actual result summary is in `ASR_PILOT_REPORT.md` (private raw transcripts are local-only). The adapter loads the ignored project-root `.env` without printing the key.

faster-whisper is a sensible local secondary when weights and hardware are available. Meta Omnilingual ASR is a possible coverage comparison. Silero or WebRTC VAD would replace or supplement RMS activity candidates when installable. YAMNet/PANNs would provide event evidence only with local weights and their actual class map. pyannote would provide diarization if installed and model access is available. These tools were not installed or executed in this environment.

## 6. Audio decoding and preprocessing

The archive contains WAV. The profiler reads one WAV member at a time, records complete source-member and decoded-sample hashes, and calculates source rate, channels, bit depth, duration, RMS, peak, low-level fraction and near-full-scale fraction. Source recordings remain untouched. Processing copies are downmixed to mono with arithmetic mean and resampled with `scipy.signal.resample_poly` to 16 kHz; segment WAVs are PCM16. No denoising or loudness normalization is applied.

For stereo, the pipeline samples up to 250,000 uniformly strided pairs, reports channel RMS and correlation, and flags meaningful differences for review before it records that arithmetic downmix was used. The five stereo sources do not become separate diarized waveforms. A difference flag indicates that a human may want to inspect the channels; it does not choose a speaker.

## 7. Speech detection and segmentation

The current implementation is a deterministic energy activity detector: 30 ms frames, 10 ms hop, -42 dBFS floor, 280 ms gap merge, 180 ms candidate minimum, and 15 s maximum candidate length. It preserves timestamps relative to the original source after resampling. The 180 ms lower bound retains short candidates. This is **not** neural or WebRTC speech detection, does not produce natural language utterance boundaries, and cannot distinguish human speech from animal/environmental sounds. The setting for 20–30 second ASR chunks is not used by activity segmentation.

All 82 files were attempted and succeeded. The run emitted 6,475 candidates, from 82 source recordings. Candidate-duration quartiles were 1.11 s, 2.07 s, and 3.48 s; maximum candidate length was 15.0 s. These are candidate durations, not verified utterance durations. No candidate overlap was inferred.

## 8. Speaker diarization and overlap

No diarization model or reference labels were available. Speaker IDs and confidence are null for all rows. Overlap is unknown, not false. The pipeline does not separate audio sources. Future pyannote integration should retain within-recording speaker IDs and uncertain/overlap flags, and keep the original mixed clip wherever speakers overlap.

## 9. Multilingual language identification

No language model ran on the full corpus. The language summary still reports 0 labelled and 6,475 unlabelled candidates. The pilot API returned `detected_language_code` for seven non-empty outputs and no code for the empty output. These are unverified model hypotheses, not independent language annotations. A future comparison should preserve alternative hypotheses and disagreement, and treat neighboring same-speaker context as supporting evidence only.

## 10. ASR implementation and results

The official REST adapter validates the documented 30-second limit, transmits only when `GNANI_API_KEY` exists, sends multipart `audio_file` with Prisma v3.0, `indic-auto`, and `verbatim`, parses the documented response, retries timeouts/429/5xx with bounded backoff, and checkpoints per segment. It preserves the raw response and detected language. A missing-key test verified that no request is attempted and the transcript remains blank.

The pre-pilot full-corpus ASR gate made **0 requests** and marked 6,475 rows blocked. After credential and connectivity verification, a separate pilot made **8 requests**, all HTTP 200: **7 non-empty transcripts, 1 empty transcript, and 0 failed requests**. No other candidates were transmitted. Pilot responses remain separate from the full dataset and in human review. faster-whisper and Omnilingual were unavailable and not run. No transcript was fabricated.

## 11. Audio events and the buffalo case

No YAMNet/PANNs weights or event classifier were available. All 6,475 event fields are `unknown_acoustic_activity`; event predictions: 0. RMS activity is not evidence of human speech. Buffalo/cattle are not specifically identified. A recording with human speech and animal noise should retain the candidate human speech spans and route uncertain overlap to a reviewer, rather than discarding the complete recording. With no event model, the current candidates are all review-gated so they cannot be accepted as human speech.

## 12. Transcript validation and hallucination safeguards

All transcript strings in the **main full-corpus metadata** are blank; pilot transcripts are kept separately. Model agreement, alignment, script consistency, duration plausibility, repetition, speech rate, and WER/CER are unmeasured. WER/CER require genuine manual references. The current hard gate is conservative: missing ASR or event evidence means `HUMAN_REVIEW`, not `ACCEPT`. Two-model agreement, if later added, will not count as truth. Silence/non-speech hallucination checks need supported event windows or manual labels before they can make hard claims.

## 13. Confidence-based decisions

Current final statuses: 0 `ACCEPT`, 6,475 `HUMAN_REVIEW`, 0 `REJECT`. Reasons name missing ASR and event classification. `REPROCESS` exists as a reviewer action. Scores and thresholds remain uncalibrated. `human_reviewed` and `human_verified` are separate; only a saved accept with non-empty corrected text is marked human-verified by the UI.

## 14. Metadata schema and final dataset

`outputs/final_dataset/` contains:

- `audio/`: 6,475 derived mono PCM16 WAV candidates.
- `metadata.jsonl`, `metadata.csv`, and compatibility `dataset.jsonl`.
- `accepted.jsonl`, `human_review.jsonl`, `rejected.jsonl`.
- `language_summary.json`, `quality_report.json`, `processing_manifest.json`.
- `segments.jsonl`, `cache.json`, and `processing_events.jsonl` for reproducibility/resume.

Rows contain segment/source IDs, source filename and full WAV SHA-256, relative audio path, original-relative timestamps, duration, source/processing rates and channels, preprocessing operations, stereo statistics, segment RMS/peak indicators, speaker/language placeholders, ASR outputs, event/overlap state, decision, human-review fields, reasons, version and UTC processing timestamp. **All 6,475 audio paths exist.**

## 15. Human-review interface

`Source_Code/review_app.py` provides a clip player, waveform preview, source ID, segment/timestamps, speaker/language fields, transcript editing, event dropdown, reviewer ID, decision, and UTC review timestamp. `reviewed_decisions.jsonl` persists edits. The separate `Source_Code/pilot_review_app.py` plays all eight pilot candidates, shows read-only Prisma output and source time, offers the six requested review categories, and writes human corrections separately to `outputs/final_dataset/asr_pilot/pilot_human_review.jsonl`. Every saved pilot choice preserves the raw API response. The local `PILOT_HUMAN_REVIEW_REPORT.md` reports persisted choice counts and contains transcript text, so it is excluded from the release. The review JSONL has no reviewer identity or playback evidence; the eight CORRECT values are not independently verified listening. Six automated tests pass. Streamlit's AppTest rendered the page and exercised all eight selections; each selection exposed one audio element and correct source/segment label. A separate shell HTTP request to localhost timed out in this automation environment, so browser rendering and actual audible playback were not verified here. WAV decode checks passed for all eight clips.

## 16. Experiments and actual results

| Measure | Actual result |
|---|---:|
| Source files profiled | 82 / 82 valid |
| Source duration profiled | 5.5076 h |
| Source files attempted for candidate generation | 82 / 82 |
| Candidate-generation failures | 0 |
| Activity candidates / output WAVs | 6,475 / 6,475 |
| Candidate duration Q1 / median / Q3 / maximum | 1.11 / 2.07 / 3.48 / 15.00 s |
| Sum of per-file processing times | 82.996 s |
| Full-corpus ASR requests / candidates | 0 / 6,475 |
| Language-labelled candidates | 0 |
| Diarized candidates | 0 |
| Event-predicted candidates | 0 |
| Accept / review / reject | 0 / 6,475 / 0 |
| Missing candidate audio paths | 0 / 6,475 |
| Prisma pilot requests / successful / failed | 8 / 8 / 0 |
| Prisma pilot non-empty / empty | 7 / 1 |
| Persisted pilot CORRECT choices / pending | 8 / 0 |
| WER / CER | Not measured; no references |

An all-file second pass returned the same 6,475 candidates from the per-file SHA/version cache. It still reads source members to verify SHA-256; its purpose is to avoid re-running resampling and segment writing. Per-file logs show `cache_reused`. Six automated tests pass: profile/hash/invalid member recovery; short timestamp preservation, long split, stereo inspection and resume; missing-key ASR gating and decision merge; missing audio path rejection; varied source-disjoint pilot selection; and pilot mapping, persistence, and report generation. Synthetic test signals test plumbing only and are not real corpus evaluations.

## Separate Prisma pilot

Eight source-linked candidate clips from eight different recordings were selected using duration, RMS range, and stereo-source coverage. This selection does not imply the clips contain speech, noise, code-switching, or animal sounds. All eight WAVs existed, decoded, and were under 30 seconds. The pilot returned 8 HTTP 200 responses, 7 non-empty transcripts, 1 empty transcript, 0 failed requests, and 7 API language codes. Raw responses and mapped source metadata remain in local-only `outputs/final_dataset/asr_pilot/`; the repository report summarizes output status without publishing transcript content. A programmatic check confirmed request/response-to-segment mapping, timestamps, and source hashes. All eight pilot records contain a saved CORRECT choice, including audio_047 and audio_024; none are pending. The app stores no playback event or reviewer identity, so these choices cannot independently substantiate listening. They are not verified transcripts or main-dataset ACCEPT decisions. The full 6,475-candidate manifest was not sent or changed.

## 17. Performance and scalability

Profiling reads a bounded number of decoded PCM seconds per loop while holding only one archive member at a time for its exact raw-file hash. Activity frame temporaries are bounded to 32,768 frames. Each file cache is checkpointed when it completes; ASR results use a per-segment checkpoint sidecar. A restart may re-hash an unchanged source member, but does not repeat a completed segment conversion. Measured 82.996 s is the sum of per-file processing times for this dataset/environment; no production throughput claim is made. Output clips total about 536 MB.

## 18. Failure analysis and limitations

- No GPU, local ASR/VAD/event/diarization weights, FFmpeg, or SoundFile were available. Local ASR model installation was not attempted. Gnani API network access and credentials were available for the small pilot.
- RMS activity can emit non-speech candidates and miss low-level speech; no speech accuracy is measured.
- Stereo arithmetic downmix may blur phase-opposed content; the new channel profile flags difference but does not solve source separation.
- No ASR/LID/diarization/event metrics exist. All rows remain reviewable.
- Eight pilot category choices are CORRECT and none is pending; actual listening cannot be independently verified from the app records. The main 6,475-candidate manifest has no human-reviewed entries.
- The original audio is excluded from the deliverable ZIP and local Git tracking. Derived audio remains local and is ignored by Git.
- No GitHub CLI or authenticated GitHub workflow was available; no repository URL is claimed.

## 19. Vami context

Vami is the user's prior, separate Gnani hackathon application, described as using Prisma v3.0 and Timbre v2.5 for multilingual document/voice understanding. It is relevant experience only and is not implementation or evaluation evidence for Pramaan.

## 20. Conclusion and next steps

Pramaan processes all 82 files reproducibly into a traceable candidate review set and keeps unvalidated outputs in review. Prisma v3 returned valid API responses for an eight-candidate pilot; all eight pilot category choices currently say CORRECT and none remain pending; playback and reviewer identity are not recorded, so they are not independently verified transcripts. The 6,475-candidate full ASR run remains paused. A future batch requires user authorization; every response should remain in human review until speech/event evidence and reference-based evaluation support stronger decisions. Event and diarization models remain unavailable in this environment.

## References

- [Gnani Model API introduction: base URL and authentication](https://docs.gnani.ai/api/introduction/introduction)
- [Gnani REST transcription schema, 30-second maximum, response fields](https://docs.gnani.ai/api/STT/speech-to-text)
- [Gnani batch transcription flow and options](https://docs.gnani.ai/api/STTBatch/Introduction)
- [Gnani Prisma v3 product page](https://www.gnani.ai/resources/prisma-v3)
- [Gnani Prisma v3 technical blog](https://www.gnani.ai/resources/blogs/prisma-v3-0-speech-recognition)
- [Meta Omnilingual ASR](https://github.com/facebookresearch/omnilingual-asr)
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper)
- [Silero VAD](https://github.com/snakers4/silero-vad)
- [pyannote.audio](https://github.com/pyannote/pyannote-audio)
- [WhisperX](https://github.com/m-bain/whisperX)
- [YAMNet](https://github.com/google/yamnet)
- [jiwer](https://github.com/jitsi/jiwer)
