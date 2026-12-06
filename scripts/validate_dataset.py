from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.ingestion import normalize_frame, read_tables, suggest_mapping  # noqa: E402

parser = argparse.ArgumentParser(description="Validate a CSV/XLSX file with suggested or explicit column mappings.")
parser.add_argument("--input", required=True)
parser.add_argument("--mapping", help="JSON object mapping canonical fields to exact source column names")
args = parser.parse_args()
frame = next(iter(read_tables(args.input).values()))
mapping = json.loads(Path(args.mapping).read_text(encoding="utf-8")) if args.mapping else suggest_mapping([str(c) for c in frame.columns])
valid, rejected = normalize_frame(frame, mapping)
print(json.dumps({"records_read": len(frame), "valid_records": len(valid), "rejected_records": len(rejected), "mapping": mapping, "issues": rejected}, indent=2, default=str))
