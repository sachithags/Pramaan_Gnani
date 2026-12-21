from __future__ import annotations

import json
import io
import os
import wave
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import streamlit as st

st.set_page_config(page_title="Pramaan review queue", layout="wide")
st.title("Pramaan · Human review")
st.caption("Energy VAD candidates are not confirmed speech. Save only decisions you actually reviewed.")
manifest = Path(st.sidebar.text_input("Segment JSONL", "outputs/final_dataset/segments.jsonl"))
source_zip = st.sidebar.text_input("Original source ZIP (optional)", os.getenv("PRAMAAN_ARCHIVE", ""))
decisions_path = manifest.parent / "reviewed_decisions.jsonl"
if not manifest.exists():
    st.info("Create candidate segments with `python -m pramaan segment ...` first.")
    st.stop()
items = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines() if line.strip()]
done = set()
if decisions_path.exists():
    done = {json.loads(line)["segment_id"] for line in decisions_path.read_text(encoding="utf-8").splitlines() if line.strip()}
    st.sidebar.download_button("Export reviewed decisions (JSONL)", decisions_path.read_bytes(),
                               file_name="reviewed_decisions.jsonl", mime="application/x-ndjson")
todo = [item for item in items if item["segment_id"] not in done]
if not todo:
    st.success(f"No pending candidate clips. {len(done)} decisions saved.")
    st.stop()
index = st.sidebar.selectbox("Pending segment", range(len(todo)), format_func=lambda i: todo[i]["segment_id"])
item = todo[index]
left, right = st.columns([1, 2])
with left:
    st.write(f"**Original:** {item['original_file_id']}")
    st.write(f"**Segment:** {item['segment_id']}")
    st.write(f"**Time:** {item['start_s']:.3f}–{item['end_s']:.3f} s")
    st.write(f"**Speaker:** {item.get('speaker_id') or 'unassigned'}")
    st.write(f"**Language:** {item.get('language') or 'unassigned'}")
    st.write(f"**VAD level:** {item['median_frame_dbfs']} dBFS median frame")
    st.warning("Possible animal / music / environmental sound is not classified by this baseline.")
with right:
    audio_path = Path(item["audio_path"])
    if not audio_path.is_absolute():
        audio_path = manifest.parent / audio_path
    if audio_path.exists():
        st.audio(str(audio_path))
        try:
            with wave.open(str(audio_path), "rb") as wav:
                samples = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").astype(np.float32) / 32768.0
            stride = max(1, len(samples) // 1600)
            st.caption("Waveform preview")
            st.line_chart(samples[::stride], height=140)
        except Exception as exc:
            st.caption(f"Waveform unavailable: {exc}")
    else:
        st.error(f"Missing audio path: {audio_path}")
    with st.expander("Play original recording context"):
        if not source_zip:
            st.caption("Set the local original ZIP path in the sidebar to enable source-context playback.")
        elif not Path(source_zip).is_file():
            st.error("Original ZIP path does not exist.")
        else:
            try:
                with zipfile.ZipFile(source_zip) as archive:
                    member = next(x for x in archive.infolist() if Path(x.filename).name == item["source_filename"])
                    with archive.open(member) as raw, wave.open(raw, "rb") as original:
                        rate = original.getframerate(); channels = original.getnchannels(); width = original.getsampwidth()
                        duration = original.getnframes() / rate
                        context_start = max(0.0, item["start_s"] - 5.0)
                        context_end = min(duration, item["end_s"] + 5.0)
                        original.setpos(int(context_start * rate))
                        frames = original.readframes(max(1, int((context_end - context_start) * rate)))
                    context = io.BytesIO()
                    with wave.open(context, "wb") as excerpt:
                        excerpt.setnchannels(channels); excerpt.setsampwidth(width); excerpt.setframerate(rate); excerpt.writeframes(frames)
                st.caption(f"Original audio, {context_start:.2f}-{context_end:.2f} s at {rate} Hz / {channels} ch")
                st.audio(context.getvalue())
            except Exception as exc:
                st.error(f"Original context unavailable: {type(exc).__name__}: {exc}")
    st.write("Review reasons: " + ", ".join(item["review_reasons"]))
transcript = st.text_area("Verbatim transcript (leave blank for non-speech)", key=f"text_{item['segment_id']}")
lang = st.selectbox("Confirmed language", ["", "kn", "ta", "ml", "hi", "en", "bn", "mr", "gu", "pa", "other", "uncertain"], key=f"lang_{item['segment_id']}")
speaker = st.text_input("Confirmed within-recording speaker ID (optional)", key=f"spk_{item['segment_id']}")
event = st.selectbox("Human-reviewed event", ["unknown_acoustic_activity", "human_speech", "animal_vocalization", "cattle_or_bovine_vocalization", "music", "machinery", "environmental_noise", "silence", "mixed_speech_non_speech"], key=f"event_{item['segment_id']}")
reviewer = st.text_input("Reviewer ID or initials", key=f"reviewer_{item['segment_id']}")
decision = st.radio("Decision", ["ACCEPT", "HUMAN_REVIEW", "REJECT", "REPROCESS"], horizontal=True, key=f"decision_{item['segment_id']}")
if st.button("Save reviewed decision", type="primary"):
    record = {**item, "transcript": transcript, "language": lang or None, "speaker_id": speaker or None,
              "event_type": event, "review_status": decision, "human_reviewed": True,
              "human_verified": decision == "ACCEPT" and bool(transcript.strip()),
              "reviewer_id": reviewer.strip() or None,
              "review_timestamp_utc": datetime.now(timezone.utc).isoformat()}
    with decisions_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    st.success("Saved one reviewed decision. Select the next segment from the sidebar.")
