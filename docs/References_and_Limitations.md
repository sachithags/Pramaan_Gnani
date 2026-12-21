# References and limitations

## Gnani Prisma v3.0 API references

- [Model API introduction](https://docs.gnani.ai/api/introduction/introduction): base URL, authentication header and API overview.
- [REST transcription](https://docs.gnani.ai/api/STT/speech-to-text): `POST /stt/v3`, multipart `audio_file`, `model=prisma-v3.0`, `language_code=indic-auto`, format fields, 30-second maximum and response fields.
- [Batch transcription overview](https://docs.gnani.ai/api/STTBatch/Introduction) and [create batch job](https://docs.gnani.ai/api/STTBatch/Create_Job): documented asynchronous batch flow. Pramaan has not run a batch job.
- [Gnani Prisma v3 product page](https://www.gnani.ai/resources/prisma-v3) and [speech recognition blog](https://www.gnani.ai/resources/blogs/prisma-v3-0-speech-recognition).

Provider statements about supported languages or model performance are not measurements on this dataset.

## Other technical references

- [Meta Omnilingual ASR](https://github.com/facebookresearch/omnilingual-asr)
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper)
- [Silero VAD](https://github.com/snakers4/silero-vad)
- [pyannote.audio](https://github.com/pyannote/pyannote-audio)
- [WhisperX](https://github.com/m-bain/whisperX)
- [YAMNet](https://github.com/google/yamnet)
- [jiwer](https://github.com/jitsi/jiwer)

## Current run evidence

- 82/82 WAV sources were profiled and candidate-processed: 19,827.27 seconds (5.5076 hours), 6,475 energy-based audio-activity candidates and zero source-processing failures. These candidates are not verified speech.
- All 6,475 main manifest rows remain `HUMAN_REVIEW`; main-manifest decisions are 0 accepted, 6,475 review and 0 rejected. Full-corpus Prisma requests: 0.
- The separate pilot made eight Prisma REST requests: 8 HTTP 200, 7 non-empty transcripts, 1 empty result, 0 API failures and 7 returned language codes. The language fields are model predictions, not independently verified labels.
- The persisted pilot review JSONL contains eight saved `CORRECT` category choices and zero pending choices. The UI records neither playback events nor reviewer identity, so the records cannot independently substantiate listening or transcript correctness. They are not an accuracy evaluation or main-manifest acceptance labels.
- WER/CER were not measured because no manually verified reference transcript set exists. No speech accuracy, language accuracy, diarization or event-classification score is claimed.

## Implementation limits

- Candidate generation uses RMS energy thresholds. Loud non-speech can become a candidate and quiet speech can be missed. RMS is not a speech classifier or an SNR measurement.
- No neural VAD, independent local ASR, sound-event or animal classifier, buffalo-specific classifier, diarization, overlap detection, source separation, denoising or loudness normalization is implemented and evaluated.
- The project runs locally. The Streamlit pilot review app needs private candidate WAVs and pilot result artifacts that are excluded from the sanitized release ZIP; the app cannot play pilot audio from that ZIP alone. `localhost` is not a public demo.
- The local Git history is retained and not published. No remote or public repository URL is claimed.

Vami is separate prior-project context supplied by the user. It is not Pramaan implementation or evaluation evidence.
