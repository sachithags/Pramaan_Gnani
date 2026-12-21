# Repository audit

Audited project root: this directory. No files were removed during the audit. `.env` exists locally and matches the `.gitignore` rule; its contents were not read or printed. Git is on `main`, has existing history, 29 tracked files before this documentation cleanup, no remote, and no staged changes.

| File or directory | Purpose | Required? | Generated? | Safe for GitHub? | Recommended action |
|---|---|---:|---:|---:|---|
| `Source_Code/pramaan/` | CLI modules for profiling, candidate generation, ASR adapter, pilot and review/export | Yes | No | Yes, after secret scan | Keep and document |
| `Source_Code/*app.py`, `Source_Code/tests/`, `Source_Code/config.json` | Two local Streamlit apps, tests and energy parameters | Yes | No | Yes | Keep and document |
| `.env` | Local Gnani credential | Runtime-only | No | No | Exclude; keep ignored |
| `.env.example` | Variable-name template with empty values | Helpful | No | Yes | Keep |
| `requirements.txt` | Core runtime requirements; optional models are comments | Yes | No | Yes | Keep; clarify optional status |
| `outputs/final_dataset/audio/` (6,475 WAV, ~536 MB) | Derived energy-activity candidate audio | Pipeline output | Yes | No | Preserve locally; exclude from GitHub |
| `outputs/final_dataset/{segments,metadata,dataset,accepted,human_review,rejected}.jsonl` and `metadata.csv` | Main candidate manifest and compatibility/decision exports | Yes for local output | Yes | No; contains derived/private data and absolute-free paths | Preserve locally; document; keep ignored |
| `outputs/final_dataset/{cache,processing_events,processing_manifest,quality_report,language_summary}.json/jsonl` | Resume, provenance and aggregate run evidence | Yes for reproducibility | Yes | Local output; selected sanitized summaries can be published | Preserve locally; exclude generated cache/logs |
| `outputs/final_dataset/asr_pilot/` | Eight selected responses, raw API JSON, selection and human review | Yes for pilot audit | Yes | No for raw transcripts/audio | Preserve locally; exclude from public Git |
| `Sample_Dataset/` (1,110 WAV, ~83 MB) | Older four-source baseline clips and metadata | Historical comparison | Yes | No | Keep locally for provenance; exclude from GitHub |
| `Quality_Analysis/inspection_audio/` (5 WAV) | Profile-selected local listening excerpts | Helpful for review | Yes | No | Keep locally; exclude from GitHub |
| `Quality_Analysis/dataset_inventory.csv`, `dataset_profile.json` | 82-source inventory and profile | Yes | Yes | Safe when path-personal data is removed | Keep/document |
| `Quality_Analysis/audio_quality_report.md` | Observed baseline quality and limitations | Helpful | Yes | Yes after stale wording check | Keep/document |
| `Quality_Analysis/build_report_pdf.py` | Dependency-free report generator | Yes for report reproducibility | No | Yes | Move beside report in `reports/` |
| `reports/Pramaan_Technical_Report.md/.pdf` | Editable and rendered report formats | Yes | Generated output | Yes after transcript scan | Keep both formats |
| `reports/ASR_PILOT_REPORT.md`, `reports/PILOT_HUMAN_REVIEW_REPORT.md` | Pilot status summary and generated review report | Yes locally | Yes | ASR summary is redacted; human report includes transcript text | Preserve local artifacts; exclude detailed human report |
| `reports/AUDIO_INSPECTION_REPORT.md`, `reports/DATASET_SOURCE_VERIFICATION.md` | Source-linked samples and verification | Helpful | Yes | Yes after removing personal absolute path | Keep/document |
| `docs/IMPLEMENTATION_AUDIT.md`, `docs/ENVIRONMENT_CAPABILITY_REPORT.md`, `docs/References_and_Limitations.md` | Audit, runtime evidence and references | Helpful | No/yes | Yes after stale results are corrected | Keep/document |
| `../Pramaan_Gnani_Assignment.zip` sibling output | Convenience bundle containing generated local audio | Optional | Yes | No for public repository | Keep local; do not push |
| `__pycache__/`, `.git/` | Python bytecode and repository internals | Runtime/history | Yes | Do not add as project payload | Ignore; preserve Git history |

`dataset.jsonl` is a deliberate compatibility alias produced by `export.py`, so it is retained and documented despite overlapping metadata. Markdown/PDF versions are complementary formats, not accidental duplicate files. No project-root ZIP exists; the source archive is outside this root.

## Git history publication risk

The current working files scan found no credential pattern, no personal absolute path, and no Indic transcript text among the intended source/documentation files. A scan of all seven existing commits did find a personal local path in the historical `DATASET_SOURCE_VERIFICATION.md` and Indic transcript text in the historical `ASR_PILOT_REPORT.md`. No credential pattern was found in history. Moving/sanitizing the working files does not erase those earlier Git blobs. Keep the existing history intact for this review, and do not publish this history to a public repository until the user approves a history rewrite or chooses a private repository. No remote is configured.
