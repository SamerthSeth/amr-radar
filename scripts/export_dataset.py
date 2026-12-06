from __future__ import annotations

import argparse
import json
from pathlib import Path

parser = argparse.ArgumentParser(description="Export the normalized records from an ingestion report as CSV.")
parser.add_argument("--input", required=True)
parser.add_argument("--output", required=True)
args = parser.parse_args()
import pandas as pd
report = json.loads(Path(args.input).read_text(encoding="utf-8"))
pd.DataFrame(report.get("valid", [])).to_csv(args.output, index=False)
print(f"Exported {len(report.get('valid', []))} rows to {args.output}")
