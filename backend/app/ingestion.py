"""Format inspection and validation for manually downloaded CSV/XLSX exports."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pandas as pd

CANONICAL_FIELDS = {
    "country_code": ["country code", "country_code", "iso3", "iso alpha-3"],
    "country_name": ["country", "country name", "country_name", "territory"],
    "reporting_year": ["year", "reporting year", "reporting_year"],
    "pathogen": ["pathogen", "bacterial pathogen", "organism"],
    "antibiotic": ["antibiotic", "antimicrobial", "drug"],
    "infection_type": ["infection type", "infection_type", "specimen", "syndrome"],
    "tested_count": ["tested", "tested count", "interpretable ast", "isolates tested"],
    "resistant_count": ["resistant count", "resistant", "number resistant"],
    "intermediate_count": ["intermediate count", "intermediate", "number intermediate"],
    "susceptible_count": ["susceptible count", "susceptible", "number susceptible"],
    "denominator": ["denominator", "interpretable results", "interpretable ast results"],
    "resistance_percentage": ["resistance percentage", "resistance (%)", "% resistant", "resistance_percent"],
}


def read_tables(path: str | Path) -> dict[str, pd.DataFrame]:
    file = Path(path)
    if file.suffix.lower() == ".csv":
        return {file.stem: pd.read_csv(file)}
    if file.suffix.lower() == ".xlsx":
        return pd.read_excel(file, sheet_name=None)
    raise ValueError("Supported formats are CSV and XLSX.")


def suggest_mapping(columns: list[str]) -> dict[str, str | None]:
    normalized = {str(column).strip().lower().replace("_", " "): str(column) for column in columns}
    return {
        field: next((normalized[candidate.replace("_", " ")] for candidate in candidates if candidate.replace("_", " ") in normalized), None)
        for field, candidates in CANONICAL_FIELDS.items()
    }


def profile_file(path: str | Path) -> dict[str, Any]:
    result = {"filename": Path(path).name, "sheets": []}
    for name, frame in read_tables(path).items():
        result["sheets"].append({
            "name": name,
            "rows": int(len(frame)),
            "columns": [str(c) for c in frame.columns],
            "missing_by_column": {str(k): int(v) for k, v in frame.isna().sum().items()},
            "mapping_suggestions": suggest_mapping([str(c) for c in frame.columns]),
            "preview": json.loads(frame.head(5).to_json(orient="records", date_format="iso")),
        })
    return result


def normalize_frame(frame: pd.DataFrame, mapping: dict[str, str | None]) -> tuple[list[dict], list[dict]]:
    required_fields = ("country_code", "country_name", "reporting_year", "pathogen", "antibiotic", "infection_type")
    missing_required = [field for field in required_fields if not mapping.get(field) or mapping[field] not in frame.columns]
    if missing_required:
        raise ValueError(f"Explicit mapping required for canonical fields or mapped source columns are missing: {', '.join(missing_required)}")
    valid, rejected, seen = [], [], set()
    for index, raw in frame.iterrows():
        row_id = str(index + 2)
        row = {field: raw[column] for field, column in mapping.items() if column and column in frame.columns}
        issues = []
        for field in ("country_code", "country_name", "pathogen", "antibiotic", "infection_type"):
            if pd.isna(row.get(field)) or not str(row.get(field)).strip():
                issues.append(f"missing required value: {field}")
        try:
            year = int(row["reporting_year"])
            if not 1900 <= year <= 2200:
                issues.append("reporting year outside supported range")
        except (TypeError, ValueError):
            year = None
            issues.append("invalid reporting year")
        percentage = row.get("resistance_percentage")
        if pd.isna(percentage):
            percentage = None
        else:
            try:
                percentage = float(str(percentage).replace("%", "").strip())
                if not 0 <= percentage <= 100:
                    issues.append("resistance percentage outside 0..100")
            except ValueError:
                percentage = None
                issues.append("invalid resistance percentage")
        counts: dict[str, int | None] = {}
        for field in ("tested_count", "resistant_count", "intermediate_count", "susceptible_count", "denominator"):
            raw_count = row.get(field)
            if raw_count is None or pd.isna(raw_count):
                counts[field] = None
                continue
            try:
                numeric = float(str(raw_count).replace(",", "").strip())
                if numeric < 0 or not numeric.is_integer():
                    raise ValueError
                counts[field] = int(numeric)
            except (TypeError, ValueError):
                counts[field] = None
                issues.append(f"invalid non-negative integer: {field}")
        denominator = counts["denominator"] if counts["denominator"] is not None else counts["tested_count"]
        for field in ("resistant_count", "intermediate_count", "susceptible_count"):
            count = counts[field]
            if count is not None and denominator is not None and count > denominator:
                issues.append(f"{field} exceeds the denominator")
        if all(counts[field] is not None for field in ("resistant_count", "intermediate_count", "susceptible_count")) and denominator is not None:
            if sum(counts[field] or 0 for field in ("resistant_count", "intermediate_count", "susceptible_count")) != denominator:
                issues.append("susceptibility category counts do not sum to the denominator")
        derived = percentage is None and counts["resistant_count"] is not None and denominator is not None and denominator > 0
        if derived:
            percentage = round((counts["resistant_count"] / denominator) * 100, 6)
        code = str(row.get("country_code", "")).strip().upper()
        if code and not re.fullmatch(r"[A-Z0-9]{3}", code):
            issues.append("country_code must be a three-character country/area identifier")
        key = (
            code.casefold(), str(year),
            *(str(row.get(field, "")).strip().casefold() for field in ("pathogen", "antibiotic", "infection_type")),
        )
        warnings = []
        if key in seen:
            warnings.append("possible duplicate dimension group; row retained for review")
        seen.add(key)
        if issues:
            rejected.append({"source_row_id": row_id, "issues": issues, "values": {k: str(v) for k, v in row.items()}})
            continue
        normalized = {k: (None if pd.isna(v) else v) for k, v in row.items()}
        normalized["_original_values"] = {str(column): None if pd.isna(raw[column]) else str(raw[column]) for column in frame.columns}
        normalized.update(counts)
        normalized["country_code"] = code
        normalized["country_name"] = str(row["country_name"]).strip()
        normalized["reporting_year"] = year
        normalized["resistance_percentage"] = percentage
        normalized["original_source_measure"] = None if pd.isna(row.get("resistance_percentage")) else str(row.get("resistance_percentage"))
        normalized["observation_type"] = "derived" if derived else "reported"
        normalized["quality_warnings"] = warnings
        normalized["source_row_id"] = row_id
        valid.append(normalized)
    return valid, rejected
