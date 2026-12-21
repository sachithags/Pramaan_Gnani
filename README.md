# Pramaan: Evidence-Gated Multilingual ASR Dataset Curation Pipeline

**Gnani AI Assignment | 21 December 2026**

## 1. Project overview

Pramaan is an evidence-gated audio dataset curation pipeline designed to transform large collections of unlabelled, multilingual conversational recordings into traceable, reviewable and quality-controlled speech datasets.

The central design principle is simple:

**Audio activity is not automatically speech, an ASR transcript is not automatically correct, and a model prediction is not ground truth.**

A reliable speech dataset must distinguish between acoustic activity, human speech, language, speaker identity, audio events and transcript correctness. Pramaan keeps these signals separate and uses conservative decisions to prevent unsupported transcripts from entering an accepted training dataset.

## 2. Problem statement

Large-scale multilingual ASR training requires thousands of hours of diverse audio. Such recordings may contain:

- Multiple speakers and overlapping conversations.
- Different languages, accents and code-mixed speech.
- Background noise, music and machinery.
- Animal sounds and other non-speech events.
- Short utterances, pauses and incomplete speech.
- Incorrect, incomplete or hallucinated ASR transcripts.

A naive pipeline that segments audio based only on volume and accepts every ASR output can introduce serious label noise.

For example, an animal call may trigger an activity detector. An ASR model may then produce text even when no human speech is present. Similarly, language identification on a very short utterance may be uncertain.

**Pramaan addresses this problem through traceability, independent evidence signals, conservative confidence gating and human review.**

## 3. Proposed solution

Pramaan implements a reproducible, per-recording processing workflow:

1. Ingest and validate the supplied audio archive.
2. Profile recording properties and calculate source checksums.
3. Create standardized processing copies without modifying original recordings.
4. Detect acoustic activity and generate timestamped candidate clips.
5. Preserve source-to-segment relationships and processing metadata.
6. Integrate Gnani Prisma v3.0 for multilingual ASR through its REST API.
7. Preserve raw model outputs and detected-language hypotheses.
8. Route uncertain or unverified results to human review.
9. Store human corrections separately from model predictions.
10. Export structured metadata and decision-specific dataset files.

The current implementation deliberately distinguishes completed processing from model capabilities that were not available or evaluated.

## 4. System architecture

```mermaid
flowchart TD
    A["Unlabelled multilingual audio archive"] --> B["Archive validation and source hashing"]
    B --> C["Audio profiling"]
    C --> D["Per-file processing and cache"]
    D --> E["Mono 16 kHz processing copy"]
    E --> F["Acoustic activity detection"]
    F --> G["Timestamped candidate WAV clips"]
    G --> H["Evidence and quality gate"]
    H --> I["Gnani Prisma v3 ASR integration"]
    I --> J["Transcript and language hypotheses"]
    J --> K["Human review and correction"]
    K --> L["Decision and metadata export"]
    L --> M["Accepted dataset"]
    L --> N["Human-review dataset"]
    L --> O["Rejected dataset"]
```

The architecture is modular. ASR, speech detection, diarization and event classification are separate stages rather than being treated as interchangeable predictions.

### Evidence-gated decision flow

```mermaid
flowchart TD
    A["Audio candidate"] --> B{"Audio exists and decodes?"}
    B -->|No| C["REJECT or repair"]
    B -->|Yes| D["Check activity and quality"]
    D --> E["Obtain ASR and language evidence"]
    E --> F{"Sufficient independent evidence?"}
    F -->|No| G["HUMAN_REVIEW"]
    F -->|Yes| H{"Human or validated quality check"}
    H -->|Uncertain| G
    H -->|Verified usable| I["ACCEPT"]
    H -->|Verified unusable| C
```

This is the intended decision policy. In the measured baseline, all 6,475 candidates remain in `HUMAN_REVIEW`; no automatic acceptance is claimed.

## 5. Audio ingestion and preprocessing

The supplied `combined_audio.zip` archive was validated and processed without modifying the original recordings.

The pipeline records:

- Source filename and source-member SHA-256.
- Decoded PCM-sample SHA-256.
- Recording duration, sample rate and channel count.
- PCM bit depth, RMS and peak indicators.
- Low-level sample fraction and near-full-scale sample fraction.
- Stereo channel statistics and differences.

Processing copies are converted to mono 16 kHz PCM for consistent downstream processing. Original-relative timestamps are retained.

Stereo recordings are inspected before arithmetic downmixing. Channel differences are flagged for review; the pipeline does not assume that different channels represent different speakers.

## 6. Activity detection and segmentation

The current baseline uses a deterministic energy-based activity detector.

| Parameter | Setting |
|---|---:|
| Frame duration | 30 ms |
| Hop length | 10 ms |
| Activity floor | -42 dBFS |
| Gap merge | 280 ms |
| Minimum candidate | 180 ms |
| Maximum candidate | 15 seconds |

The detector creates timestamped audio activity candidates. It is **not a neural speech VAD** and cannot independently distinguish human speech from animal sounds, music or machinery.

The short-candidate threshold is intentionally low to avoid discarding brief utterances. All candidates remain subject to further validation.

## 7. Multilingual ASR integration

Gnani Prisma v3.0 is integrated as the primary ASR service through the documented REST API.

The adapter uses:

- HTTPS endpoint: `https://api.vachana.ai/stt/v3`
- Authentication header: `X-API-Key-ID`
- Multipart audio field: `audio_file`
- Model: `prisma-v3.0`
- Automatic Indic language mode: `indic-auto`
- Maximum REST clip duration: 30 seconds

The adapter preserves the original response, transcript, detected language when returned, model information, request status and processing metadata.

It also supports bounded retries and per-segment checkpointing. Credentials are loaded from an ignored local environment file and are not included in the release.

### Pilot experiment

An eight-candidate pilot was executed against clips from eight different source recordings.

| Measure | Result |
|---|---:|
| API requests attempted | 8 |
| HTTP 200 responses | 8 |
| Non-empty transcripts | 7 |
| Empty transcripts | 1 |
| Failed requests | 0 |
| Returned language codes | 7 |

The pilot confirms that the API integration can return responses for these selected clips. It does **not** establish transcript accuracy. The transcripts and language codes remain model outputs until checked against the audio by a human reviewer.

The pilot is stored separately and was not merged into the main 6,475-candidate manifest.

## 8. Transcript validation and evidence gating

Pramaan avoids treating ASR output as an automatically trusted label.

Potential validation signals include:

- Audio and transcript availability.
- Language consistency.
- Transcript duration and speech-rate plausibility.
- Repetition and incomplete-output checks.
- Independent ASR comparison.
- Human correction and verification.
- Speech and non-speech event evidence.

These signals must be interpreted carefully. Two ASR models agreeing does not prove that a transcript is correct. WER and CER require genuine reference transcripts.

The present implementation does not claim that these unexecuted validation models or metrics have been evaluated.

### Decision categories

| Decision | Meaning |
|---|---|
| ACCEPT | Sufficient evidence supports a usable, verified record. |
| HUMAN_REVIEW | Evidence is missing, uncertain or conflicting. |
| REJECT | Evidence establishes that a record is unusable. |
| REPROCESS | A reviewer requests another processing attempt. |

`REPROCESS` is an action, not a final dataset quality class.

## 9. Metadata and dataset outputs

Each candidate is associated with source and processing metadata, including:

- Segment and source recording identifiers.
- Original-relative start and end timestamps.
- Duration and relative audio path.
- Source hashes and audio properties.
- Preprocessing information.
- Stereo inspection statistics where applicable.
- Speaker and language fields.
- ASR transcript and model information.
- Event and overlap states.
- Decision, review status and decision reasons.
- Processing version and timestamp.

The dataset export includes structured JSONL and CSV metadata, audio clips, decision-specific manifests, quality summaries and processing logs.

Human corrections are kept separately from original ASR responses so that model predictions remain auditable.

## 10. Human-review workflow

Pramaan includes a Streamlit review interface for inspecting candidate audio and saving reviewer decisions.

The pilot review interface presents:

- Audio playback.
- Source recording and segment identifiers.
- Original timestamps.
- Prisma transcript and detected language.
- Review category.
- Corrected transcript and language fields.
- Reviewer and review timestamp.

Pilot review categories include `CORRECT`, `PARTIALLY_CORRECT`, `INCORRECT`, `NON_SPEECH`, `UNCLEAR` and `EMPTY`.

Human corrections are persisted separately and do not overwrite original model responses.

## 11. Actual experimental results

The following are measured results from the current implementation, not projected targets.

| Experiment | Actual result |
|---|---:|
| Valid source WAV files | 82 |
| Total source audio | 19,827.27 seconds |
| Total source duration | 5.5076 hours |
| Source files attempted | 82 / 82 |
| Candidate-generation failures | 0 |
| Activity candidate clips generated | 6,475 |
| Candidate WAV files present | 6,475 / 6,475 |
| ASR pilot requests | 8 |
| Successful HTTP responses | 8 |
| Non-empty pilot transcripts | 7 |
| Empty pilot transcripts | 1 |
| Main-manifest ACCEPT | 0 |
| Main-manifest HUMAN_REVIEW | 6,475 |
| Main-manifest REJECT | 0 |
| Full-corpus ASR requests | 0 |
| Full-corpus language-labelled candidates | 0 |
| Diarized candidates | 0 |
| Event-model predictions | 0 |

The all-file candidate-generation process completed without source-processing failures. A subsequent pass reused the per-file cache.

Four baseline automated tests passed before the pilot integration, and six automated tests passed after the pilot-review functionality was added.

These tests verify software behaviour and data integrity; they are not a benchmark of speech-recognition accuracy.

## 12. Scalability and reproducibility

Pramaan uses per-file processing and checkpointing to support restartable execution.

Key mechanisms include:

- One archive member processed at a time.
- Bounded PCM and frame processing.
- Source checksums for traceability.
- Per-file cache entries.
- Structured processing events and logs.
- Per-segment ASR checkpointing.
- Relative audio paths for portable exports.
- Separate raw model responses and human-review records.

The measured sum of per-file processing times for the baseline candidate-generation run was approximately 82.996 seconds on the available environment. This is a dataset-specific measurement, not a production-scale throughput guarantee.

## 13. Limitations and future improvements

The current implementation is a conservative baseline and is not yet a fully validated multilingual speech dataset.

The following remain necessary:

1. Replace or supplement energy activity detection with a validated speech VAD.
2. Run full-corpus ASR after pilot transcript review and explicit batch authorization.
3. Validate transcripts with genuine human references and report WER/CER.
4. Add robust segment-level language identification and code-mixing validation.
5. Integrate speaker diarization and overlap detection.
6. Integrate a supported audio-event classifier to distinguish speech from non-speech events.
7. Calibrate confidence thresholds using labelled validation data.
8. Expand human review and quality-control sampling.

No buffalo or cattle detection is claimed. Such labels require actual event-class evidence and validation; acoustic amplitude alone cannot identify an animal.

## 14. Conclusion

Pramaan establishes a traceable and restartable foundation for multilingual ASR dataset curation. It profiles the complete supplied archive, generates 6,475 audio activity candidates, preserves source relationships and integrates Gnani Prisma v3.0 through a successful eight-request pilot.

Its key contribution is the evidence-gated approach: uncertain outputs remain reviewable rather than being silently accepted as ground truth.

The current results demonstrate complete baseline candidate generation and working pilot API integration. Full-corpus transcription, diarization, event classification and reference-based accuracy evaluation remain future execution stages.

## 15. Project resources

- **GitHub repository:** https://github.com/sachithags/Pramaan_Gnani
- **Technical report:** `reports/Pramaan_Technical_Report.pdf`
- **Assignment mapping:** `ASSESSMENT_MAPPING.md`
- **Submission archive:** `submission/Pramaan_Gnani_Assignment_Submission.zip`

The project is submitted with explicit separation between implemented functionality, measured results, model hypotheses, unverified outputs and future work.