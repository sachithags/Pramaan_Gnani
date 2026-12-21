# Pramaan: Evidence-Gated Multilingual ASR Dataset Curation Pipeline

**Technical report**  
**Gnani AI assignment**  
**21 December 2026**

---

## Abstract

This project examines how an unlabelled collection of multilingual recordings can be prepared for automatic speech recognition (ASR) training without treating every sound or machine-generated transcript as reliable speech data. The implemented system, Pramaan, validates an audio archive, profiles its recordings, creates timestamped audio-activity candidates, preserves source-level traceability and provides a review workflow. It also integrates Gnani Prisma v3.0 through the documented REST interface.

The supplied archive contained 82 WAV recordings with a combined duration of 19,827.27 seconds (5.5076 hours). The baseline pipeline processed all 82 recordings and produced 6,475 audio-activity candidate clips. All candidate audio paths were checked, and no source-processing failures were recorded. A separate eight-clip Prisma pilot produced seven non-empty transcripts and one empty response. The pilot outputs have not been human-verified and were not merged into the main candidate manifest.

The work is therefore a reproducible curation baseline, not a claim that 6,475 verified speech utterances have been produced. Speech VAD, full-corpus ASR, speaker diarization, overlap detection and sound-event classification remain incomplete. The system keeps uncertain records in human review rather than silently promoting them to training labels.

## 1. Introduction and problem definition

A multilingual ASR dataset is only as useful as its labels. Recordings collected from conversations or field environments may contain several languages, accents, short turns, code-switching, overlapping speakers, background music, machinery and animal sounds. Some recordings may also contain long pauses, clipped words or very low-level speech.

A simple pipeline can introduce errors at several points. An energy threshold may identify a loud animal call as activity. An ASR model may return text for an unclear or non-speech segment. A language identifier may be unreliable when the utterance is only a few hundred milliseconds long. If those outputs are accepted automatically, incorrect labels become part of the training data.

The task addressed here is to build a pipeline that can process a collection of unlabelled audio, preserve useful speech candidates and keep uncertain outputs traceable for further checking.

The project treats the following as separate questions:

1. Is there measurable acoustic activity?
2. Does the activity contain human speech?
3. Which language or languages are present?
4. Which speaker produced the speech?
5. What words were spoken?
6. Is the transcript sufficiently supported to be used as a training label?

A positive answer to one question does not establish the others. For example, voice activity detection (VAD) is not language identification, and an ASR transcript is not proof that the segment contains speech.

## 2. Objectives and scope

The implementation was developed around these objectives:

- Validate the supplied archive and identify unreadable or malformed audio.
- Record duration, sample rate, channel count and signal-level measurements.
- Preserve source identity and original-relative timestamps through preprocessing.
- Generate short, reproducible candidate clips from long recordings.
- Avoid discarding short candidate regions solely because they are brief.
- Integrate a multilingual ASR service using its documented request format.
- Preserve raw model responses and distinguish model hypotheses from verified labels.
- Provide a persistent human-review path for corrections and uncertain results.
- Export metadata in formats suitable for later filtering and dataset construction.
- Make processing restartable through source hashes, caches and checkpoints.

The current implementation focuses on archive auditing, preprocessing, energy-based activity segmentation, traceability, Prisma pilot integration and human-review plumbing. It does not claim to have completed every model stage in the proposed end-to-end workflow.

## 3. Dataset and initial audit

The input archive was `combined_audio.zip`. It was inspected without modifying the original archive. ZIP integrity and WAV decoding checks passed for all 82 members.

| Property | Observed result |
|---|---:|
| WAV recordings | 82 |
| Total duration | 19,827.27 seconds |
| Total duration in hours | 5.5076 |
| Shortest recording | `audio_075.wav`, 0.352 s |
| Longest recording | `audio_017.wav`, 1,870.761 s |
| 16 kHz recordings | 61 |
| 44.1 kHz recordings | 6 |
| 48 kHz recordings | 15 |
| Mono recordings | 77 |
| Stereo recordings | 5 |
| 16-bit PCM recordings | 81 |
| 24-bit PCM recordings | 1 |

The inventory also records sample-level indicators. Twenty-one recordings had more than half of their samples below -40 dBFS, and 14 recordings contained samples at or above 99.9% of full scale. These are screening measurements only. A low sample level is not the same as a human-labelled silence interval, and a near-full-scale sample does not by itself prove audible clipping.

Both the source-member SHA-256 and decoded PCM-sample SHA-256 are recorded in the inventory. The hashes make it possible to check that a segment is still linked to the source recording from which it was generated.

## 4. Method and system design

### 4.1 Processing overview

The pipeline processes one source recording at a time. This keeps memory use bounded and makes it possible to resume work without repeating every conversion.

```mermaid
flowchart TD
    A["Audio archive"] --> B["Validate ZIP and WAV members"]
    B --> C["Profile recordings and calculate hashes"]
    C --> D["Per-file cache and processing log"]
    D --> E["Create mono 16 kHz processing copy"]
    E --> F["Detect acoustic activity"]
    F --> G["Write timestamped candidate WAV clips"]
    G --> H["Attach source and signal metadata"]
    H --> I["Evidence gate"]
    I --> J["Prisma ASR pilot / later batch"]
    J --> K["Transcript and language hypotheses"]
    K --> L["Human review and correction"]
    L --> M["Export metadata and decision subsets"]
```

The diagram shows the intended route through the system. The current measured baseline reaches candidate generation for the complete archive. Prisma was exercised on a separate pilot set, not on all candidate clips.

### 4.2 Archive validation and profiling

The profiler opens each WAV member and reads decoded PCM in bounded blocks. It records the duration, source sample rate, channel count, bit depth, RMS level, peak level and related signal indicators. The source recording is not overwritten.

Two hashes are useful for different reasons. The member hash identifies the complete WAV file as stored in the archive. The PCM hash identifies the decoded sample content. Together they support source verification even when a processing copy is converted to a different format.

The profile also checks stereo recordings. It samples channel pairs and calculates channel RMS and correlation. A noticeable channel difference is recorded for inspection. It is not interpreted as proof of two speakers: a stereo recording may contain different microphones, room effects or phase differences.

### 4.3 Audio preprocessing

For consistent downstream handling, processing copies are downmixed to mono and resampled to 16 kHz using `scipy.signal.resample_poly`. Candidate clips are written as PCM16 WAV files. Original recordings remain unchanged, and candidate start and end times are expressed relative to the original source.

No denoising or loudness normalization is applied in this baseline. This is deliberate: an unvalidated enhancement step could remove quiet speech or change acoustic evidence. The current work records signal properties rather than claiming that noisy recordings have been cleaned.

Arithmetic averaging is used for mono downmixing. It is simple and reproducible, but can reduce content when stereo channels are strongly out of phase. The channel inspection flag is intended to make such cases visible for later review.

### 4.4 Activity detection and segmentation

The available baseline uses an energy-based detector. It calculates frame-level signal energy and groups nearby active frames into candidate regions.

| Parameter | Value |
|---|---:|
| Frame duration | 30 ms |
| Hop length | 10 ms |
| Activity threshold | -42 dBFS |
| Gap merged between active regions | 280 ms |
| Minimum candidate duration | 180 ms |
| Maximum candidate duration | 15 s |

A short minimum duration was chosen so brief conversational turns would not be removed by a high duration threshold. The maximum duration limits clip size and keeps candidates below the 30-second limit of the Prisma REST transcription endpoint.

This method detects acoustic activity, not speech. A loud animal call, a door impact or machinery can pass an energy threshold. Quiet speech can also be missed. For that reason, the output is named an *activity candidate* rather than a verified utterance. The threshold is a first-stage screening rule, not a speech classifier.

The segmentation stage preserves timestamps after resampling and writes each candidate as an individual WAV. It does not infer speaker boundaries or overlap.

### 4.5 Language identification and ASR

Gnani Prisma v3.0 was selected for the first ASR integration because the published service supports multilingual Indic speech recognition and automatic Indic language handling. The adapter uses the documented REST endpoint:

- Endpoint: `https://api.vachana.ai/stt/v3`
- Authentication header: `X-API-Key-ID`
- Audio field: `audio_file` (multipart upload)
- Model: `prisma-v3.0`
- Language mode: `indic-auto`
- Maximum REST clip duration: 30 seconds

The adapter checks clip duration before sending a request. It retains the response, transcript, returned language code and request metadata. Bounded retries are used for transient failures, and per-segment checkpoints are intended to prevent completed requests from being repeated after a restart. The API credential is read from a local ignored environment file and is not part of the release.

A returned language code is treated as a model hypothesis. It is not an independently verified language label. This matters for very short utterances and code-mixed speech, where a single segment may not provide enough context for a confident language decision.

### 4.6 Transcript validation

A transcript should not be accepted just because an ASR endpoint returned HTTP 200. HTTP success confirms that a request was handled; it does not measure whether the words match the audio.

A complete validation stage would examine transcript availability, language consistency, duration plausibility, repetition, incomplete output, independent recognizer disagreement and human corrections. These checks have different strengths. For example, agreement between two recognizers can be useful evidence, but both models may make the same error.

Word error rate (WER) and character error rate (CER) require a reference transcript prepared or checked by a human. They cannot be calculated meaningfully from model output alone. No WER or CER is reported for this dataset because reference transcripts were not available.

### 4.7 Speaker diarization and audio events

Diarization assigns speaker labels to speech regions. It is different from source separation and does not automatically separate overlapping voices. The current environment did not have an available diarization model and weights, so speaker IDs and confidence remain unset. Overlap is recorded as unknown rather than assumed absent.

Sound-event classification is also a separate task. It could help distinguish human speech from animal calls, music or machinery, but no suitable event model and weights were available in the runtime. No animal or buffalo classification is claimed. An animal call may activate the energy detector; amplitude alone cannot identify the animal.

### 4.8 Evidence-gated decisions

The system uses conservative decision categories:

| Status | Interpretation |
|---|---|
| `ACCEPT` | Evidence supports a usable, verified record. |
| `HUMAN_REVIEW` | Evidence is missing, uncertain or conflicting. |
| `REJECT` | Evidence establishes that the record is unusable. |
| `REPROCESS` | A reviewer requests another processing attempt. |

`REPROCESS` is an action rather than a final quality class. In the present full-corpus baseline, all 6,475 candidates remain in `HUMAN_REVIEW`. No candidate is automatically accepted as human speech.

```mermaid
flowchart TD
    A["Candidate clip"] --> B{"File exists and decodes?"}
    B -->|No| C["Reject or repair"]
    B -->|Yes| D["Inspect signal and activity"]
    D --> E["Obtain ASR / language evidence"]
    E --> F{"Evidence sufficient?"}
    F -->|No or conflicting| G["Human review"]
    F -->|Yes| H["Verify transcript and speech"]
    H -->|Usable and verified| I["Accept"]
    H -->|Unusable| C
    H -->|Unclear| G
```

This gate prevents the pipeline from turning missing model outputs into false confidence. It also keeps raw model predictions separate from reviewer corrections.

## 5. Implementation and outputs

The implementation includes archive profiling, candidate generation, source hashing, per-file caching, structured processing events, the Prisma REST adapter, JSONL/CSV exports and Streamlit review interfaces.

The main dataset directory contains the candidate audio and metadata exports. The metadata records segment and source IDs, source filename and hash, relative audio path, original-relative timestamps, duration, source and processing audio properties, preprocessing details, stereo statistics, language and speaker placeholders, ASR fields, event and overlap state, decision, review fields, reasons and processing timestamps.

The pilot review application presents each of the eight pilot clips with its source time, Prisma transcript, returned language and audio player. The reviewer can choose one of six categories: `CORRECT`, `PARTIALLY_CORRECT`, `INCORRECT`, `NON_SPEECH`, `UNCLEAR` or `EMPTY`. Corrections are stored separately from the original API response. The review interface and persistence logic were tested, but playback and clicks were not visually verified in the automation environment.

## 6. Experiments and results

### 6.1 Full archive candidate-generation run

| Measure | Result |
|---|---:|
| Source WAV files profiled | 82 / 82 |
| Total source duration | 5.5076 hours |
| Source files attempted for segmentation | 82 / 82 |
| Candidate-generation failures | 0 |
| Activity candidate clips generated | 6,475 |
| Candidate WAV files present | 6,475 / 6,475 |
| Missing candidate audio paths | 0 |
| Sum of per-file processing times | 82.996 s |
| Main-manifest ACCEPT | 0 |
| Main-manifest HUMAN_REVIEW | 6,475 |
| Main-manifest REJECT | 0 |

The candidate-duration quartiles were 1.11, 2.07 and 3.48 seconds. The longest candidate was 15 seconds. These values describe the generated activity candidates; they should not be read as verified speech-turn statistics.

A second pass returned the same 6,475 candidates and reused the per-file cache. The source members were still hashed so that cache reuse did not rely only on filenames.

### 6.2 Prisma pilot

Eight candidates from eight different recordings were selected for a small integration test. The selection covered a range of durations and signal levels and included a stereo-source recording. Those selection properties do not establish that the clips contain speech, code-switching or animal sounds.

| Pilot result | Count |
|---|---:|
| Requests attempted | 8 |
| HTTP 200 responses | 8 |
| Non-empty transcripts | 7 |
| Empty transcripts | 1 |
| Failed requests | 0 |
| Returned language codes | 7 |

All eight input clips existed, decoded and were within the REST duration limit. Request-to-segment mapping, timestamps and source hashes were checked. The raw responses and mapped metadata are stored separately under the pilot output directory.

The pilot establishes that the adapter can reach the service and parse responses for these eight clips. It does not establish semantic transcript accuracy. No pilot transcript has been marked human-verified, and the pilot was not merged into the main 6,475-row manifest.

### 6.3 Software tests

Six automated tests passed after the pilot-review functionality was added. They cover the existing pipeline checks together with pilot source mapping, review persistence and report-count behaviour. These tests check software operation and data integrity; they are not ASR accuracy tests.

## 7. Runtime and practical constraints

The checked environment was Windows 11 with Python 3.13, CPU-only PyTorch and no CUDA device. NumPy, SciPy, requests, TensorFlow CPU and Streamlit were available. Model weights for the considered speech VAD, ASR, diarization and event-classification options were not present in the checked local caches. FFmpeg and FFprobe were also absent.

The Gnani API was reachable for the eight-request pilot. Package and model downloads were not available during the environment check, so local model alternatives were not installed or run. This distinction is important: the API pilot succeeded, but the absence of local model packages and weights prevented a fair local-model comparison.

The measured 82.996 seconds is the sum of per-file processing times for this archive and machine. It is not a throughput claim for thousands of hours. Production-scale operation would need quota planning, concurrency controls, storage management, monitoring and a larger validation set.

## 8. Limitations and next work

The current results leave several important tasks open:

1. **Speech VAD:** replace or supplement energy screening with a trained VAD and evaluate missed and false speech regions.
2. **Full-corpus ASR:** review the pilot first, then run a resumable batch with API quota and cost controls. Keep uncertain responses in review.
3. **Language validation:** check returned language codes against human labels, especially for short turns and code-mixed speech.
4. **Transcript evaluation:** build a reference set and report WER/CER by language and recording condition.
5. **Diarization:** add a suitable model, retain within-recording speaker IDs and evaluate speaker assignment and overlap.
6. **Event classification:** add a model with a documented class map and evaluate speech, animal, music and machinery cases.
7. **Threshold calibration:** use a labelled validation set to set decision thresholds rather than choosing confidence cut-offs by intuition.
8. **Human quality control:** review a representative sample across languages, durations and acoustic conditions and record reviewer agreement.

Until those stages are completed, the 6,475 clips should be treated as candidate material for curation, not as a finished speech-training corpus.

## 9. Conclusion

Pramaan provides a traceable and restartable baseline for preparing multilingual audio for ASR dataset construction. It validates and profiles the complete supplied archive, creates 6,475 timestamped activity candidates, preserves source hashes and metadata, and provides a separate Prisma pilot and human-review path.

The main design decision is to keep evidence levels separate. An activity detector does not prove speech, an ASR response does not prove transcript correctness, and an API language code is not a human-verified language label. This conservative approach leaves more work for review, but reduces the risk of adding unsupported labels to a training dataset.

The implementation has completed full-archive candidate generation and an eight-request Prisma integration pilot. Full-corpus transcription, diarization, event classification and reference-based accuracy evaluation remain future work.

## References

1. Gnani AI, *Model API Introduction* — https://docs.gnani.ai/api/introduction/introduction
2. Gnani AI, *Speech-to-Text REST API* — https://docs.gnani.ai/api/STT/speech-to-text
3. Gnani AI, *Batch Speech-to-Text* — https://docs.gnani.ai/api/STTBatch/Introduction
4. Gnani AI, *Prisma v3* — https://www.gnani.ai/resources/prisma-v3
5. SYSTRAN, *faster-whisper* — https://github.com/SYSTRAN/faster-whisper
6. Silero, *Silero VAD* — https://github.com/snakers4/silero-vad
7. pyannote, *pyannote.audio* — https://github.com/pyannote/pyannote-audio
8. Meta, *Omnilingual ASR* — https://github.com/facebookresearch/omnilingual-asr
9. Google, *YAMNet* — https://github.com/google/yamnet
10. WhisperX — https://github.com/m-bain/whisperX
11. jiwer — https://github.com/jitsi/jiwer
