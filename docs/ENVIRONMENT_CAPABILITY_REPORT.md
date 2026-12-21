# Environment Capability Check

Checked on 2026-12-21 in the existing project workspace.

| Item | Observed |
|---|---|
| Python | 3.13.7, 64-bit Windows build |
| OS | Windows 11, build 26300 |
| CPU | Intel Family 6 Model 186; 10 physical / 12 logical cores |
| RAM | 15.69 GiB |
| GPU/CUDA | PyTorch 2.6.0+cpu; CUDA unavailable; `nvidia-smi` absent |
| Python package versions observed in the finalization environment | NumPy 2.1.1; SciPy 1.15.2; Requests 2.32.3; Streamlit 1.40.0 |
| Free space on C: | 38.37 GiB at check time |
| Initial shell DNS/network check | DNS lookup failed before the user configured the credential; an authorized elevated connectivity check in the later pilot resolved the host and opened TCP 443 |
| FFmpeg/ffprobe | Not installed/on PATH |
| Audio/model packages | NumPy and SciPy present; requests, TensorFlow CPU, PyTorch CPU and Streamlit present. SoundFile, librosa, torchaudio, faster-whisper, Whisper, WhisperX, Silero VAD, WebRTC VAD, pyannote, Transformers, ONNX Runtime and PANNs inference absent |
| Credentials | The user configured `GNANI_API_KEY` in the project-root `.env`; the pilot loaded it without printing the value. `HF_TOKEN` was absent. |
| Cached audio weights | No applicable ASR/VAD/diarization/event model weights were found; unrelated text embedding/chat models in cache do not provide audio inference |

## Practical conclusion

The already installed SciPy stack can decode the supplied PCM WAVs, resample, create real clips, and run the existing energy-based candidate generator. It cannot establish human speech, diarize, or identify buffalo/animal events. Installing or downloading local models was not attempted because package/model access was blocked by DNS at the check time. CPU and disk alone do not establish that a model is installed or can run. Prisma REST was later reachable and the eight-request pilot returned 8 HTTP 200 responses.

The existing Prisma adapter targets the current documented `POST https://api.vachana.ai/stt/v3` contract: header `X-API-Key-ID`; multipart `audio_file`; `model=prisma-v3.0`, `language_code=indic-auto`, and `format=verbatim`; JSON transcript and optional detected language response. REST clips are limited to 30 seconds. The adapter uses 60-second request timeout, bounded retry/backoff for connection/timeout/429/5xx failures, and a per-segment checkpoint. The 6,475 current clips are at most 15 seconds. Current documentation references: [REST transcription](https://docs.gnani.ai/api/STT/speech-to-text), [API introduction and authentication](https://docs.gnani.ai/api/introduction/introduction).

The adapter reads a project-root `.env` (without logging its contents) when the process environment does not already define the variable. `.env` is ignored by Git. The eight-request real pilot returned 8 HTTP 200 responses, 7 non-empty transcripts, 1 empty response and 0 API failures. No full-corpus ASR run has been performed; all 6,475 main candidates remain `HUMAN_REVIEW`.

## Credential handling

The project's ignored `.env` is configured locally. Its contents are not reproduced here or in tracked files. See `../reports/ASR_PILOT_REPORT.md` for the pilot results and full-corpus status.
