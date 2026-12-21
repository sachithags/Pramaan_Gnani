from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import streamlit as st

from pramaan.pilot_review import REVIEW_CATEGORIES, load_pilot, load_reviews, save_review, write_review_report

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PILOT_DIR = PROJECT_ROOT / "outputs" / "final_dataset" / "asr_pilot"
RESULTS_PATH = PILOT_DIR / "pilot_results.json"
REVIEWS_PATH = PILOT_DIR / "pilot_human_review.jsonl"
REPORT_PATH = PROJECT_ROOT / "reports" / "PILOT_HUMAN_REVIEW_REPORT.md"

st.set_page_config(page_title="Pramaan | Pilot Transcript Review", layout="wide")
st.title("Pramaan | Pilot Transcript Review")
st.caption("Review the audio and compare it with the automatically generated transcript. Save a decision only after listening. Model output and saved category choices are stored separately.")

try:
    rows = load_pilot(RESULTS_PATH)
    summary = write_review_report(REPORT_PATH, rows, REVIEWS_PATH)
    reviews = load_reviews(REVIEWS_PATH)
except Exception as exc:
    st.error(f"Pilot integrity check failed: {type(exc).__name__}: {exc}")
    st.stop()

progress = st.columns(3)
progress[0].metric("Saved decisions", summary["reviewed"])
progress[1].metric("Pending decisions", summary["pending"])
progress[2].metric("Total", summary["clips"])
st.caption("Saved decisions are separate from model output and the main 6,475-row manifest. This app does not record playback events or reviewer identity, so a saved choice alone cannot prove that the clip was listened to.")

labels = [f"{'✓ saved' if r['segment_id'] in reviews else '• pending'} · {r['original_file_id']} · "
          f"{r['segment_id']} · {r['start_s']:.3f}–{r['end_s']:.3f} s" for r in rows]
selected_idx = st.selectbox("Pilot candidate", range(len(rows)), format_func=lambda i: labels[i])
item = rows[selected_idx]
sid = item["segment_id"]
review = reviews.get(sid, {})
clip_path = (PROJECT_ROOT / "outputs" / "final_dataset" / item["audio_path"]).resolve()
if review:
    st.success(f"Saved category choice: {review['review_category']} · {review.get('review_timestamp_utc', 'timestamp unavailable')}")
else:
    st.info("Pending decision — no category choice has been saved for this clip.")

left, right = st.columns([1, 1.3])
with left:
    st.subheader("Source and audio")
    st.write(f"**Source recording ID:** `{item['original_file_id']}`")
    st.write(f"**Source file:** `{item['source_filename']}`")
    st.write(f"**Segment ID:** `{sid}`")
    st.write(f"**Original time:** {item['start_s']:.3f}–{item['end_s']:.3f} s")
    st.write(f"**Duration:** {item['duration_s']:.3f} s")
    st.audio(clip_path.read_bytes(), format="audio/wav")
    st.caption("This is the exact candidate WAV submitted to Prisma, mapped to the source timestamps above.")

with right:
    st.subheader("Prisma v3 output (preserved)")
    st.write(f"**Request status:** {item['request_status']} · HTTP {item.get('http_status')}")
    st.write(f"**Model:** {item.get('returned_model') or item.get('model')}")
    st.write(f"**Prisma detected language (model output):** {item.get('detected_language_code') or 'none returned'}")
    st.text_area("Prisma transcript", value=item.get("transcript", ""), height=150,
                 key=f"prisma_view_{sid}", disabled=True)
    with st.expander("Raw API response (read-only)"):
        st.json(item.get("raw_response", {}))

st.subheader("Your decision")
with st.expander("Review category guide", expanded=True):
    st.markdown(
        "The app records a saved category, but it does not log playback events or reviewer identity. A saved choice is not independent proof that the clip was listened to.\n\n"
        "- **CORRECT** — transcript matches the audible speech.\n"
        "- **PARTIALLY_CORRECT** — some words are wrong or missing.\n"
        "- **INCORRECT** — transcript does not match the audio.\n"
        "- **NON_SPEECH** — no usable human speech is audible.\n"
        "- **UNCLEAR** — you cannot confidently judge the clip.\n"
        "- **EMPTY** — Prisma returned no transcript. This describes the model result; it does not mean the audio is non-speech. Audible speech with an empty result is an ASR miss."
    )
current_category = review.get("review_category")
options = ["— choose after listening —", *REVIEW_CATEGORIES]
category_index = options.index(current_category) if current_category in REVIEW_CATEGORIES else 0
with st.form(f"pilot_review_{sid}", clear_on_submit=False):
    category = st.selectbox("Review category", options, index=category_index,
                            help="Choose a category only after listening to this clip.")
    corrected_transcript = st.text_area(
        "Corrected transcript (editable; this does not overwrite Prisma output)",
        value=review.get("corrected_transcript", item.get("transcript", "")), height=150)
    corrected_language = st.text_input(
        "Corrected language (optional; e.g. kn-IN)", value=review.get("corrected_language", ""))
    submitted = st.form_submit_button("Save category choice", type="primary")

if submitted:
    if category not in REVIEW_CATEGORIES:
        st.error("Select a review category after listening before saving.")
    else:
        record = {
            "segment_id": sid,
            "original_file_id": item["original_file_id"],
            "source_filename": item["source_filename"],
            "source_sha256": item["source_sha256"],
            "audio_path": item["audio_path"],
            "start_s": item["start_s"],
            "end_s": item["end_s"],
            "duration_s": item["duration_s"],
            "review_category": category,
            "prisma_model": item.get("returned_model") or item.get("model"),
            "prisma_language": item.get("detected_language_code"),
            "prisma_transcript": item.get("transcript", ""),
            "prisma_http_status": item.get("http_status"),
            "prisma_request_id": item.get("request_id"),
            "prisma_raw_response": item.get("raw_response", {}),
            "corrected_transcript": corrected_transcript,
            "corrected_language": corrected_language.strip() or None,
            "human_reviewed": True,
            "review_timestamp_utc": datetime.now(timezone.utc).isoformat(),
        }
        try:
            save_review(REVIEWS_PATH, record, {r["segment_id"] for r in rows})
            summary = write_review_report(REPORT_PATH, rows, REVIEWS_PATH)
            st.success(f"Saved category choice for {sid}. {summary['reviewed']} of 8 decisions saved.")
            st.rerun()
        except Exception as exc:
            st.error(f"Could not save review: {type(exc).__name__}: {exc}")

if REVIEWS_PATH.exists():
    st.download_button("Download saved pilot reviews", REVIEWS_PATH.read_bytes(),
                       file_name="pilot_human_review.jsonl", mime="application/x-ndjson")
st.download_button("Download review report", REPORT_PATH.read_bytes(),
                   file_name="PILOT_HUMAN_REVIEW_REPORT.md", mime="text/markdown")
