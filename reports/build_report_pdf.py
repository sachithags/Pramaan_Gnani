"""Dependency-free PDF generator for the report when the runtime has no TeX bundle."""
from __future__ import annotations
import re
from pathlib import Path

OUT = Path(__file__).resolve().parent / "Pramaan_Technical_Report.pdf"
SECTIONS = [
("1. Executive summary", "Pramaan is a conservative, runnable baseline for profiling an audio archive, making short activity candidates, preserving timestamps and hashes, caching completed files, and routing uncertainty to human review. The audit found 82 valid WAV files totaling 19,827.27 seconds (5.5076 hours). Four contrastive files produced 1,110 energy-activity candidates in about 13.6 seconds. All remain in HUMAN_REVIEW. None was automatically accepted, rejected, transcribed, or language-labelled. No event classifier, ASR model, diarization weights, Gnani credentials, or reference annotations were available. This is not a claim that all files were transcribed or buffalo was detected."),
("2. Problem understanding", "Useful human speech must survive beside animal and environmental noise, without turning VAD-triggered activity into trusted ASR text. Activity is not speech; speech is not language identity; ASR agreement is not ground truth; diarization is not source separation."),
("3. Research and technology selection", "Gnani describes Prisma v3.0 as supporting nine Indian languages plus English, four writing modes, and code-mixed speech. Its public materials describe Auto-LID and REST, streaming, and batch options. These are vendor claims, not measurements on this archive. Prisma is the proposed primary integration, but no API key was configured and no request was sent. faster-whisper is a CTranslate2 Whisper implementation. Meta Omnilingual ASR is an optional multilingual comparison. Silero detects activity, not human-versus-animal identity. YAMNet provides broad AudioSet class scores; buffalo/cattle must not be claimed unless the actual class map has that subtype. pyannote supplies diarization components; WhisperX combines ASR, alignment, and optional diarization; jiwer computes WER/CER when reference text exists. None of these models was run here."),
("4. System architecture", "Implemented path: read-only ZIP inspection and content hash; streaming PCM profile; file-level cache; mono 16 kHz processing copy; RMS activity candidates; short clips with original-relative timestamps; explicit unknown event and review state; Streamlit review UI; path-checked dataset export. ASR, event classification, and diarization remain optional integrations. Acceptance must require independent evidence."),
("5. Audio profiling", "The archive passed ZIP CRC validation and all 82 WAV headers decoded. Rates: 16 kHz (61), 44.1 kHz (6), 48 kHz (15). Channels: mono (77), stereo (5). PCM: 16-bit (81), 24-bit (1). Shortest: audio_075.wav, 0.352 s. Longest: audio_017.wav, 1,870.761 s (31m 10.8s). Twenty-one files had more than half their samples below -40 dBFS. Fourteen files had samples at or above 99.9% full scale. These are screening signals, not validated silence or audible distortion. RMS dBFS is not SNR; no noise-only reference or event annotations exist. Per-file values and hashes are in dataset_inventory.csv and dataset_profile.json."),
("6. Audio-event detection", "No YAMNet, PANNs, or other event model was installed. The baseline records unknown_acoustic_activity; it does not label human speech, animal, cattle, or buffalo. VAD is not an animal-versus-human classifier. A future adapter should preserve actual model class, score, version, time span, and uncertainty. A buffalo subtype requires an explicit supported class and validation. Keep human-speech regions from mixed recordings and send uncertain overlap to review."),
("7. Preprocessing", "Source WAVs were not changed. Selected clips were downmixed and resampled to 16 kHz, then written as mono PCM16. SciPy is available and used; SoundFile is an optional writer. FFmpeg was not available, so non-WAV transcoding was not exercised. Source and processing rates are recorded. No aggressive denoising or unnecessary normalization was applied."),
("8. Speech segmentation", "The energy VAD uses 30 ms frames and 10 ms hop, joins gaps up to 280 ms, and creates candidates no longer than 15 s. The 0.18 s lower bound retains short activity candidates but does not prove speech. Future ASR should use about 20-30 s windows with 1-2 s overlap and chunk checkpoints. Current cache checkpoints by file. ASR chunk resume is not implemented because ASR did not run."),
("9. Speaker diarization", "No diarization model or reference annotation was available; speaker IDs are null. A future pyannote integration should keep IDs consistent within each recording only and flag short turns, overlap, and uncertain assignments. Diarization does not create clean isolated speaker waveforms."),
("10. Multilingual language identification", "No language labels were emitted. Future runs should preserve recording and segment hypotheses, confidence, candidates, script, and disagreement reasons. Compare Prisma Auto-LID and independent ASR hypotheses when actually run. Script alone is not spoken-language evidence; Hindi and Urdu must not be reassigned solely from script. Same-speaker neighbors can inform a short turn without overriding local evidence."),
("11. ASR transcription", "No ASR was executed. Prisma v3.0 is the proposed primary integration because the assignment requests it and Gnani markets Indian code-mixed support. faster-whisper is a practical local secondary when weights and compute are available; Omnilingual ASR can extend coverage. Keep verbatim and normalized output separate where the model supports it. Never mark text human-verified before reviewer confirmation."),
("12. Transcript quality validation", "No transcript or reference exists, so model agreement, alignment, language/script consistency, missing speech, truncation, speaking rate, WER, and CER are null. The schema reserves model and alignment fields. Future validation compares independent systems as evidence but still checks audio and event gates."),
("13. Hallucination detection", "Text on silence, animal-only windows, or environmental-only windows should trigger hard review or rejection only after those event types have evidence. Empty ASR output is not automatically a rejection because speech may have been missed. Repeated phrases, abnormal text/audio ratio, suspicious decoding, and truncation should be explicit reasons. These checks were not measured here."),
("14. Disagreement resolution", "Retain both ASR outputs, local audio span, language candidates, and event evidence. Confidence averaging cannot rescue a hard failure. Re-run with a language hint or alternate model only with recorded evidence; unresolved cases go to human review."),
("15. Confidence-based decisions", "Baseline candidates use HUMAN_REVIEW because ASR and event evidence are absent. Export result: 0 accepted, 1,110 review, 0 rejected. Full pipeline: ACCEPT requires strong independent audio/event and transcript evidence; HUMAN_REVIEW covers uncertainty; REJECT is for corrupted or unusable/non-speech-only data after evidence; REPROCESS is an action. No weighted threshold is calibrated. Thresholds remain provisional until a reviewed set exists."),
("16. Metadata schema", "Rows include segment and source IDs, output path, source-relative times, duration, rates, original channels, source hash, pipeline version, speaker/language placeholders, transcript and model outputs, event metadata, overlap, review reasons, status, and rejection reasons. Path validation found zero missing paths out of 1,110. JSONL, CSV, decision subsets, and quality JSON are emitted. No speaker-disjoint split is created without reliable identities."),
("17. Experimental results", "Measured: 82 files profiled, 0 failures, 5.5076 h; 4 files segmented (017, 042, 063, 075); 1,110 candidates; 11.586 s summed per-file processing time (about 21.2 s shell wall time including archive read and hashing); 0 accepted / 1,110 review / 0 rejected; 0 missing paths. WER/CER, language distribution, event metrics, and diarization metrics were not measured because references and models were absent. The cached rerun returned the same candidates. Candidate count is not speech count. No synthetic or planted-error tests were run."),
("18. Scalability", "Streaming profile blocks avoid loading the full archive. Hash-keyed file manifests support resume; candidate processing batches by member. Frame scoring uses bounded temporary blocks, though each selected WAV member is decoded per file. Any future long-file ASR stage needs durable chunk-level checkpoints and bounded requests. Four-file CPU timing must not be extrapolated to production."),
("19. Limitations", "The runtime had no network DNS/PyPI access, FFmpeg binary, SoundFile package, ASR/event/diarization weights, or API credentials. SciPy provides WAV output fallback. Representative clips were computationally profiled and segmented but not perceptually annotated. Buffalo remains unresolved, not a claimed detection. Human review and references are required."),
("20. Conclusion", "Pramaan establishes an auditable ingestion and review foundation. Its key result is safe abstention: it preserves candidate regions and refuses to turn VAD activity into transcript text or animal identity. Next: review a representative subset, integrate one event classifier and one ASR engine, evaluate against manually verified references, calibrate decisions, then expand."),
("21. References", "Gnani Prisma product: https://www.gnani.ai/resources/prisma-v3\nGnani Prisma blog: https://www.gnani.ai/resources/blogs/prisma-v3-0-speech-recognition\nGnani developer docs: https://docs.gnani.ai/\nMeta Omnilingual ASR: https://github.com/facebookresearch/omnilingual-asr\nfaster-whisper: https://github.com/SYSTRAN/faster-whisper\nSilero VAD: https://github.com/snakers4/silero-vad\npyannote.audio: https://github.com/pyannote/pyannote-audio\nWhisperX: https://github.com/m-bain/whisperX\nYAMNet: https://github.com/google/yamnet\njiwer: https://github.com/jitsi/jiwer\n\nPrior project context: Vami, as described by the user, was a separate multilingual document-understanding application using Prisma v3.0 and Timbre v2.5. It is relevant background, not Pramaan implementation or evaluation evidence."),
]

def esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

def wrap(text: str, limit: int = 102) -> list[str]:
    out=[]
    for raw in text.splitlines() or [""]:
        words=raw.split(); line=""
        for word in words:
            if len(line) + len(word) + bool(line) > limit:
                out.append(line); line=word
            else: line += (" " if line else "") + word
        out.append(line)
    return out

def build() -> None:
    # Page content uses built-in Helvetica so the file is self-contained.
    pages: list[list[tuple[str, str]]] = [[]]
    y = 790
    def add(text: str, font: str = "F1", size: int = 9, leading: int = 13) -> None:
        nonlocal y, pages
        for line in wrap(text):
            if y < 54:
                pages.append([]); y = 790
            pages[-1].append((f"{font} {size} {y} {esc(line)}", "text"))
            y -= leading
    markdown = OUT.parent / "Pramaan_Technical_Report.md"
    lines = markdown.read_text(encoding="utf-8").splitlines()
    add("Pramaan: Evidence-Gated Multilingual ASR", "F2", 16, 22)
    add("Dataset Curation Pipeline", "F2", 16, 24)
    in_fence = False
    for raw in lines[1:]:
        line = raw.strip()
        if not line or line == "---":
            y -= 4
            continue
        if line.startswith("```"):
            if "mermaid" in line:
                add("Data flow: archive -> profile -> cache -> processing copy -> activity candidates -> evidence gate -> review -> validated export.", "F1", 9, 13)
                in_fence = True
            elif in_fence:
                in_fence = False
            continue
        if in_fence:
            continue
        if line.startswith("# "):
            continue
        if line.startswith("## "):
            if y < 90:
                pages.append([]); y = 790
            add(line[3:], "F2", 12, 18); y -= 3
            continue
        if line.startswith("|---") or line.startswith("| ---"):
            continue
        line = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", line)
        line = line.replace("**", "").replace("`", "")
        if line.startswith("| "):
            line = "- " + line.strip("| ").replace(" | ", " / ")
        elif line.startswith("- "):
            line = "- " + line[2:]
        add(line, "F1", 9, 13)
        if y < 56:
            pages.append([]); y = 790
    objs: list[bytes] = []
    def obj(data: bytes) -> int:
        objs.append(data); return len(objs)
    catalog_id = 1; pages_id = 2
    objs.extend([b"", b""])
    font1 = obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    font2 = obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")
    page_ids=[]
    for index, lines in enumerate(pages, 1):
        commands=["BT", "/F1 8 Tf", "42 25 Td", f"(Pramaan | Technical Report | {index}) Tj", "ET"]
        for entry, _ in lines:
            font,size,ypos,text=entry.split(" ",3)
            commands += ["BT", f"/{font} {size} Tf", f"42 {ypos} Td", f"({text}) Tj", "ET"]
        stream="\n".join(commands).encode("latin-1",errors="replace")
        content_id=obj(f"<< /Length {len(stream)} >>\nstream\n".encode()+stream+b"\nendstream")
        page_id=obj(f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 {font1} 0 R /F2 {font2} 0 R >> >> /Contents {content_id} 0 R >>".encode())
        page_ids.append(page_id)
    objs[catalog_id-1]=f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode()
    objs[pages_id-1]=f"<< /Type /Pages /Count {len(page_ids)} /Kids [".encode()+b" ".join(f"{i} 0 R".encode() for i in page_ids)+b"] >>"
    data=bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets=[0]
    for i, body in enumerate(objs,1):
        offsets.append(len(data)); data += f"{i} 0 obj\n".encode()+body+b"\nendobj\n"
    xref=len(data); data += f"xref\n0 {len(objs)+1}\n0000000000 65535 f \n".encode()
    for off in offsets[1:]: data += f"{off:010d} 00000 n \n".encode()
    data += f"trailer\n<< /Size {len(objs)+1} /Root {catalog_id} 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    OUT.write_bytes(data)
    print(f"Created {OUT} ({len(pages)} pages, {len(data)} bytes)")

if __name__ == "__main__": build()
