# Dataset Source Verification

Verification date: 2026-12-21. The original archive was read directly; it was not modified.

- Source archive: `combined_audio.zip`, supplied at a local Downloads path outside this repository (absolute user path intentionally omitted from repository documentation)
- Archive size: 2,236,222,516 bytes
- Archive SHA-256: `b00847915b6e62a83833b372eca8b52031a21a0e5b80b2e03da75124cacd3403`
- ZIP integrity: passed (`ZipFile.testzip()` returned no corrupt member)
- WAV members / valid WAV headers: 82 / 82
- Total decoded duration: 19827.269559 seconds (5.5075749 hours)
- Previous inventory member hashes matching archive: 82/82; mismatches or missing: 0
- Previous processing manifest sources matching archive content hashes: 82/82; missing: 0; mismatches: 0
- Manifest reported attempted/succeeded/failed: 82/82/0
- Generated segment records: 6475 from 82 source recordings; records with unknown source or wrong source hash: 0/0
- Generated WAV files: 6475; successfully decoded and header-checked: 6475; invalid/missing: 0
- Sum of candidate clip durations: 16751.809 seconds. These are energy-activity candidates, not verified speech or transcriptions.

## Conclusion

The prior 6,475 clips are traceable to this exact archive: all 82 source hashes match the archive and all segment source hashes match their corresponding members. The outputs are actual mono WAV audio (16 kHz), not metadata-only entries: all 6,475 files exist and decode. Every source recording has at least one candidate; the prior manifest reports no source failures. This verifies provenance and file integrity, not that candidates contain human speech.
