# Assignment Requirement Mapping

| Assignment requirement | Pramaan implementation | Evidence | Current status |
|---|---|---|---|
| Long recording segmentation | Energy-based candidate segmentation | `Source_Code/pramaan/segment.py`; README – How the pipeline works | Partially implemented. Activity candidates are not verified utterances. |
| Candidate audio and timestamps | Mono 16 kHz PCM16 WAV candidates with source-relative timestamps and hashes | `Source_Code/pramaan/segment.py`; `Source_Code/pramaan/profile.py` | Implemented and checked across 6,475 candidates. |
| Multilingual ASR | Gnani Prisma v3 REST adapter and separate eight-candidate pilot | `Source_Code/pramaan/asr.py`; `Source_Code/pramaan/pilot.py`; `reports/ASR_PILOT_REPORT.md` | Pilot integration tested; full-corpus ASR not run. |
| Language identification | Prisma-returned language codes | `Source_Code/pramaan/asr.py`; pilot report | Model outputs only; not independently verified. |
| Transcript validation | Empty-output handling and separate review decisions/corrections | `Source_Code/pramaan/pilot_review.py`; `Source_Code/pilot_review_app.py` | Partially implemented; no reference-based accuracy evaluation. |
| Human review | Local Streamlit review application with saved categories and corrections | `Source_Code/pilot_review_app.py`; `Source_Code/pramaan/pilot_review.py` | Implemented for pilot review; playback and reviewer identity are not recorded. |
| Speaker identification / diarization | No diarization model in the current pipeline | README – Current limitations | Not implemented. |
| Metadata and export | JSONL/CSV exports with source mapping, timestamps, audio properties and status | `Source_Code/pramaan/export.py`; `Source_Code/tests/` | Implemented and tested. |
| Reproducibility and scalability | Hashes, per-file caching, checkpoints and processing logs | `Source_Code/pramaan/profile.py`; `Source_Code/pramaan/segment.py` | Partially implemented; distributed processing and production-scale throughput not tested. |
| Noise and non-speech handling | Audio profiling and review-gated candidates | `Source_Code/pramaan/profile.py`; README – Current limitations | Partially implemented; no animal or sound-event classifier. |

## Result interpretation

The 6,475 full-corpus records are audio-activity candidates and remain under `HUMAN_REVIEW`. The eight Prisma pilot requests are separate from the main manifest.

The pilot returned eight successful HTTP responses, seven non-empty transcripts and one empty transcript. Saved pilot category choices are not independent proof of listening or transcript accuracy.

No WER/CER, language accuracy, diarization accuracy, source separation or animal-classification results are claimed.