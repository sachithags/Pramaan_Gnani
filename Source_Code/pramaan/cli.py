from __future__ import annotations

import argparse
import json
from pathlib import Path

from .profile import inventory_zip
from .segment import segment_archive
from .export import export_dataset
from .asr import transcribe_manifest
from .pilot import run_pilot


def main() -> None:
    parser = argparse.ArgumentParser(prog="pramaan", description="Evidence-gated audio profiling and candidate segmentation")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("profile", help="profile WAV members in a ZIP without modifying source")
    p.add_argument("archive", type=Path); p.add_argument("--out", type=Path, required=True)
    s = sub.add_parser("segment", help="make energy VAD candidate clips from selected ZIP members")
    s.add_argument("archive", type=Path); s.add_argument("--out", type=Path, required=True)
    s.add_argument("--files", nargs="+", help="WAV base names; omit to process every WAV")
    s.add_argument("--config", type=Path, default=Path(__file__).resolve().parents[1] / "config.json")
    e = sub.add_parser("export", help="validate paths and write dataset split-by-decision files")
    e.add_argument("manifest", type=Path); e.add_argument("--out", type=Path, required=True)
    a = sub.add_parser("asr", help="transcribe <=30 s segment WAVs with official Gnani Prisma REST")
    a.add_argument("manifest", type=Path); a.add_argument("--limit", type=int)
    pilot = sub.add_parser("pilot", help="run a varied 1–10 segment Prisma pilot and preserve raw responses")
    pilot.add_argument("manifest", type=Path); pilot.add_argument("--out", type=Path, required=True)
    pilot.add_argument("--count", type=int, default=8)
    args = parser.parse_args()
    if args.command == "profile":
        rows = inventory_zip(args.archive, args.out)
        print(json.dumps({"files": len(rows), "valid": sum(x.get("integrity") == "ok" for x in rows), "inventory": str(args.out / "dataset_inventory.csv")}))
        return
    if args.command == "export":
        print(json.dumps(export_dataset(args.manifest, args.out)))
        return
    if args.command == "asr":
        print(json.dumps(transcribe_manifest(args.manifest, limit=args.limit)))
        return
    if args.command == "pilot":
        print(json.dumps(run_pilot(args.manifest, args.out, args.count)))
        return
    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    if args.files:
        filenames = args.files
    else:
        import zipfile
        with zipfile.ZipFile(args.archive) as zf:
            filenames = [Path(x.filename).name for x in zf.infolist() if not x.is_dir()]
    segments = segment_archive(args.archive, args.out, filenames, cfg)
    print(json.dumps({"files_requested": len(filenames), "candidate_segments": len(segments), "manifest": str(args.out / "segments.jsonl")}))


if __name__ == "__main__":
    main()
