from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.ingestion import normalize_frame, read_tables, suggest_mapping  # noqa: E402
from app.database import SessionLocal  # noqa: E402
from app.import_service import import_records  # noqa: E402
from app.database import engine  # noqa: E402
from app.models import Base  # noqa: E402

parser = argparse.ArgumentParser(description="Normalize a manually downloaded GLASS export to a reviewable JSON report.")
parser.add_argument("--input", required=True)
parser.add_argument("--sheet", help="XLSX sheet name; defaults to the first sheet")
parser.add_argument("--mapping", help="JSON object mapping canonical fields to exact source column names")
parser.add_argument("--output", default="data/processed/import-report.json")
parser.add_argument("--dataset-type", default="amr", choices=["amr"])
parser.add_argument("--source-name", default="WHO GLASS export")
parser.add_argument("--source-url", default="https://worldhealthorg.shinyapps.io/glass-dashboard/")
parser.add_argument("--attribution", default="WHO GLASS source export; review applicable terms before redistribution.")
parser.add_argument("--dataset-version")
parser.add_argument("--retrieved-at", help="Source retrieval date in YYYY-MM-DD format")
parser.add_argument("--commit", action="store_true", help="Persist valid rows to the configured local database after reviewing the report")
args = parser.parse_args()
tables = read_tables(args.input)
sheet_name = args.sheet or next(iter(tables))
if sheet_name not in tables:
    parser.error(f"Sheet {sheet_name!r} not found; available: {', '.join(tables)}")
frame = tables[sheet_name]
mapping = json.loads(Path(args.mapping).read_text(encoding="utf-8")) if args.mapping else suggest_mapping([str(c) for c in frame.columns])
valid, rejected = normalize_frame(frame, mapping)
years = [row["reporting_year"] for row in valid]
missing_fields = {
    field: int(frame[column].isna().sum())
    for field, column in mapping.items()
    if column and column in frame.columns
}
issue_counts = Counter(issue for row in rejected for issue in row.get("issues", []))
report = {"original_filename": Path(args.input).name, "source": args.source_name, "source_url": args.source_url,
          "attribution": args.attribution, "sheet": sheet_name,
          "dataset_type": args.dataset_type, "records_read": len(frame), "valid_records": len(valid), "rejected_records": len(rejected),
          "duplicate_warning_count": sum(bool(row.get("quality_warnings")) for row in valid),
          "missing_fields": missing_fields, "validation_issue_counts": dict(issue_counts),
          "dataset_version": args.dataset_version, "retrieved_at": args.retrieved_at,
          "data_period_start": min(years) if years else None, "data_period_end": max(years) if years else None,
          "report_generated_at": datetime.now(timezone.utc).isoformat(), "imported_at": None,
          "mapping": mapping, "valid": valid, "rejected": rejected}
Path(args.output).parent.mkdir(parents=True, exist_ok=True)
Path(args.output).write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
print(json.dumps({k: report[k] for k in ("original_filename", "records_read", "valid_records", "rejected_records", "mapping")}, indent=2))
if args.commit:
    if not valid:
        parser.error("Cannot activate a dataset with no valid observations; the validation report was written.")
    retrieved_at = date.fromisoformat(args.retrieved_at) if args.retrieved_at else None
    checksum = hashlib.sha256(Path(args.input).read_bytes()).hexdigest()
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        outcome = import_records(db, valid, source_name=args.source_name, source_url=args.source_url,
                                 attribution=args.attribution, original_filename=Path(args.input).name,
                                 checksum=checksum, dataset_version=args.dataset_version,
                                 retrieved_at=retrieved_at, rejected_rows=rejected)
    report["imported_at"] = outcome.get("imported_at")
    report["import"] = outcome
    Path(args.output).write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    print(json.dumps(outcome, indent=2))
