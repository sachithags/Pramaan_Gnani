# Limitations and remaining work

## Current implementation limits

- Candidate regions use an energy floor, not neural Silero/WebRTC speech VAD. Loud non-speech can trigger; quiet speech can be missed.
- No denoising or loudness normalization is performed. That avoids altering source evidence, but difficult speech remains difficult.
- Stereo sources are arithmetic-mean downmixed after channel profiles are recorded. Phase-opposed speech may be attenuated; no source separation exists.
- No speaker diarization, overlap detection/separation, multilingual recording-level LID, independent ASR or audio-event classifier has run.
- The energy detector cannot reliably distinguish human speech, buffalo/animal calls, music, machinery or environmental noise.
- Seven of eight pilot responses have text and language codes. Eight persisted category choices say CORRECT, but the app records neither playback events nor reviewer identity. The choices cannot independently substantiate listening or verified transcripts, and do not establish aggregate transcript accuracy.
- All 6,475 main candidates remain HUMAN_REVIEW. A non-empty API transcript is not an acceptance signal.
- No human reference set exists, so WER/CER and calibrated confidence/decision thresholds are unavailable.
- Prisma pilot used short REST requests. It is not live streaming. Full batch rate limits and account quota have not been established.
- Local Streamlit code compiles and starts. Browser access from the automation environment timed out, so the rendered UI and actual playback controls were not end-to-end verified here; WAV decoding and review persistence logic were tested.
- Optional model packages/weights are absent in the observed CPU-only environment. No local neural inference or throughput is claimed.

## Safe next steps

1. If these pilot choices are to be used as verified labels, re-review the clips with an auditable reviewer process; the current app does not record playback or reviewer identity.
2. Before a full Prisma batch, confirm account quota/rate limit and add explicit pacing, durable failure status and resume tests.
3. Add a suitable speech VAD and event classifier only when packages/weights and an evaluation plan are available; keep speech/animal claims separate.
4. Create human reference transcripts and event/speaker annotations before reporting WER/CER or automatic acceptance.
5. Reconcile historical Git history containing pilot transcript text before any public push. Current working-tree cleanup cannot remove data from older commits; no remote is configured.
