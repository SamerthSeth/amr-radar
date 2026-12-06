from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.ingestion import profile_file  # noqa: E402

parser = argparse.ArgumentParser(description="Profile a CSV or XLSX surveillance export without importing it.")
parser.add_argument("--input", required=True)
args = parser.parse_args()
print(json.dumps(profile_file(args.input), indent=2, ensure_ascii=False))
