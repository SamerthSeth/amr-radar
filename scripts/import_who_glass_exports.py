"""Build the app's 2018–2024 bundle from official WHO GLASS chart exports.

The CSV exports are preserved as downloaded. The importer reads country rows
from the latest-year boxplot exports and historical trend exports. It keeps the
2024 boxplot rows for combinations available in both sources, then adds the
WHO trend chart's country rows for 2018–2023. It does not pool, interpolate,
model, or recalculate resistance values.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EXPORT_DIR = REPO_ROOT / "data/official/who_glass_2024/source_exports"
DEFAULT_TIMESERIES_DIR = REPO_ROOT / "data/official/who_glass_2024/time_series_exports"
DEFAULT_OUTPUT = REPO_ROOT / "frontend/public/glass_amr_2018_2024.json"
DEFAULT_MANIFEST = REPO_ROOT / "data/official/who_glass_2024/manifest.json"

SOURCE_URL = "https://worldhealthorg.shinyapps.io/glass-dashboard/"
SOURCE_NAME = "WHO GLASS AMR (2018–2024 observations; 2026 dashboard refresh)"
DATASET_VERSION = "Dashboard refresh 2026-11-30; comparable trend exports 2018–2024"
RETRIEVED_AT = "2026-12-06"
OBSERVATION_YEAR = 2024
ATTRIBUTION = (
    "World Health Organization (WHO), Global Antimicrobial Resistance and Use "
    "Surveillance System (GLASS), unadjusted country-reported observations. "
    "Historical country trend exports cover 2018–2024; latest-year chart exports "
    "are for 2024. Dashboard refreshed 30 November 2026. Retrieved 6 December 2026. "
    "Credit WHO and reporting countries; no WHO endorsement is implied. Reuse "
    "is subject to the WHO data policy and terms and conditions."
)

BOX_HEADER = [
    "Specimen",
    "PathogenName",
    "AntibioticName",
    "Iso3",
    "CountryTerritoryArea",
    "WHORegionName",
    "InterpretableAST",
    "Resistant",
    "ResistancePercentage",
]

TIMESERIES_HEADER = [
    "Iso3",
    "CountryTerritoryArea",
    "WHORegionName",
    "Year",
    "Specimen",
    "PathogenName",
    "AbTargets",
    "TotalSpecimenIsolates",
    "InterpretableAST",
    "Resistant",
    "PercentResistant",
]

SPECIMEN_TYPES = {
    "BLOOD": "Bloodstream",
    "STOOL": "Gastrointestinal",
    "UROGENITAL": "Gonorrhoea",
    "URINE": "Urinary tract",
}


def source_number(value: str | None) -> float | None:
    if value is None or not value.strip() or value.strip().upper() in {"NA", "N/A", "NAN", "NULL"}:
        return None
    parsed = float(value)
    if not math.isfinite(parsed):
        return None
    return parsed


def source_count(value: str | None, *, filename: str, line_number: int, column: str) -> int | None:
    parsed = source_number(value)
    if parsed is None:
        return None
    if not parsed.is_integer() or parsed < 0:
        raise ValueError(f"{filename}:{line_number}: {column} is not a non-negative whole number: {value!r}")
    return int(parsed)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_export(path: Path) -> tuple[dict[str, str], list[dict[str, Any]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source)
        rows = list(reader)

    filters: dict[str, str] = {}
    for row in rows[:12]:
        if row and ":" in row[0]:
            key, value = row[0].split(":", 1)
            filters[key.strip()] = value.strip()

    markers = [index for index, row in enumerate(rows) if row and row[0].strip() == "Data for boxplots"]
    if len(markers) != 1:
        raise ValueError(f"{path.name}: expected exactly one 'Data for boxplots' section; found {len(markers)}")
    marker_index = markers[0]
    if marker_index + 1 >= len(rows) or rows[marker_index + 1] != BOX_HEADER:
        found = rows[marker_index + 1] if marker_index + 1 < len(rows) else []
        raise ValueError(f"{path.name}: unexpected boxplot columns: {found!r}")

    observations: list[dict[str, Any]] = []
    for row_index, row in enumerate(rows[marker_index + 2 :], start=marker_index + 2):
        if not row or not any(cell.strip() for cell in row):
            continue
        line_number = row_index + 1
        if len(row) != len(BOX_HEADER):
            raise ValueError(f"{path.name}:{line_number}: expected {len(BOX_HEADER)} columns; found {len(row)}")
        source = dict(zip(BOX_HEADER, row, strict=True))
        specimen = source["Specimen"].strip()
        pathogen = source["PathogenName"].strip()
        country_code = source["Iso3"].strip().upper()
        country_name = source["CountryTerritoryArea"].strip()
        antibiotic = source["AntibioticName"].strip()
        region = source["WHORegionName"].strip()
        if not all((specimen, pathogen, country_code, country_name, antibiotic, region)):
            raise ValueError(f"{path.name}:{line_number}: required country or observation label is blank")
        if len(country_code) != 3 or not country_code.isalpha():
            raise ValueError(f"{path.name}:{line_number}: unexpected ISO alpha-3 country code {country_code!r}")

        tested = source_count(source["InterpretableAST"], filename=path.name, line_number=line_number, column="InterpretableAST")
        resistant = source_count(source["Resistant"], filename=path.name, line_number=line_number, column="Resistant")
        percentage = source_number(source["ResistancePercentage"])
        if tested is not None and resistant is not None and resistant > tested:
            raise ValueError(f"{path.name}:{line_number}: resistant count exceeds interpretable AST count")
        if percentage is not None and not 0 <= percentage <= 100:
            raise ValueError(f"{path.name}:{line_number}: resistance percentage is outside 0–100")
        if tested and resistant is not None and percentage is not None:
            count_percentage = 100 * resistant / tested
            if not math.isclose(percentage, count_percentage, rel_tol=0, abs_tol=1e-6):
                raise ValueError(
                    f"{path.name}:{line_number}: source percentage does not match source counts "
                    f"({percentage} vs {count_percentage})"
                )

        observations.append(
            {
                "country_code": country_code,
                "country_name": country_name,
                "who_region": region,
                "reporting_year": OBSERVATION_YEAR,
                "pathogen": pathogen,
                "antibiotic": antibiotic,
                "infection_type": specimen,
                "tested_count": tested,
                "resistant_count": resistant,
                "intermediate_count": None,
                "susceptible_count": None,
                "denominator": tested,
                "resistance_percentage": percentage,
                "observation_type": "reported",
                "source_name": SOURCE_NAME,
                "source_url": SOURCE_URL,
                "source_row_id": f"{path.name}:{line_number}",
                "source_export": path.name,
                "original_source_measure": source["ResistancePercentage"],
            }
        )

    if not observations:
        raise ValueError(f"{path.name}: no country-level observations found")

    dimensions = {(row["infection_type"], row["pathogen"]) for row in observations}
    if len(dimensions) != 1:
        raise ValueError(f"{path.name}: expected one infection/pathogen filter, found {sorted(dimensions)!r}")
    infection, pathogen = next(iter(dimensions))
    if filters.get("Infection type filter") != infection:
        raise ValueError(f"{path.name}: infection filter does not match exported rows")
    if filters.get("Bacterial pathogen filter") != pathogen:
        raise ValueError(f"{path.name}: pathogen filter does not match exported rows")
    return filters, observations


def parse_timeseries_export(path: Path) -> tuple[dict[str, str], list[dict[str, Any]]]:
    """Read the raw country rows from a WHO time-series chart export."""
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        rows = list(csv.reader(source))

    filters: dict[str, str] = {}
    for row in rows[:12]:
        if row and ":" in row[0]:
            key, value = row[0].split(":", 1)
            filters[key.strip()] = value.strip()

    infection = filters.get("Infection type filter")
    pathogen = filters.get("Bacterial pathogen filter")
    antibiotic = filters.get("Antibiotic filter")
    if not all((infection, pathogen, antibiotic)):
        raise ValueError(f"{path.name}: missing WHO chart filter metadata")

    markers = [index for index, row in enumerate(rows) if row and row[0].strip() == "Data for line plots for individual CTAs"]
    if not markers:
        if any(row and row[0].strip() == "No data available for the selected filters" for row in rows):
            return filters, []
        raise ValueError(f"{path.name}: missing individual-country data section")
    if len(markers) != 1:
        raise ValueError(f"{path.name}: expected one individual-country data section; found {len(markers)}")

    marker_index = markers[0]
    if marker_index + 1 >= len(rows) or rows[marker_index + 1] != TIMESERIES_HEADER:
        found = rows[marker_index + 1] if marker_index + 1 < len(rows) else []
        raise ValueError(f"{path.name}: unexpected trend columns: {found!r}")

    specimen = next((code for code, label in SPECIMEN_TYPES.items() if label == infection), "")
    mapped_infection = SPECIMEN_TYPES.get(specimen)
    if mapped_infection != infection:
        raise ValueError(f"{path.name}: specimen code {specimen!r} does not match filter {infection!r}")

    observations: list[dict[str, Any]] = []
    for row_index, row in enumerate(rows[marker_index + 2 :], start=marker_index + 2):
        if not row or not any(cell.strip() for cell in row):
            continue
        line_number = row_index + 1
        if len(row) != len(TIMESERIES_HEADER):
            raise ValueError(f"{path.name}:{line_number}: expected {len(TIMESERIES_HEADER)} columns; found {len(row)}")
        source = dict(zip(TIMESERIES_HEADER, row, strict=True))
        country_code = source["Iso3"].strip().upper()
        country_name = source["CountryTerritoryArea"].strip()
        region = source["WHORegionName"].strip()
        row_year = int(source["Year"])
        row_specimen = source["Specimen"].strip().upper()
        row_pathogen = source["PathogenName"].strip()
        row_antibiotic = source["AbTargets"].strip()
        if not all((country_code, country_name, region, row_pathogen, row_antibiotic)):
            raise ValueError(f"{path.name}:{line_number}: required country or observation label is blank")
        if len(country_code) != 3 or not country_code.isalpha():
            raise ValueError(f"{path.name}:{line_number}: unexpected ISO alpha-3 country code {country_code!r}")
        if row_specimen != specimen or row_pathogen != pathogen or row_antibiotic != antibiotic:
            raise ValueError(f"{path.name}:{line_number}: row labels do not match the selected chart filters")
        if not 2018 <= row_year <= OBSERVATION_YEAR:
            raise ValueError(f"{path.name}:{line_number}: trend year {row_year} is outside 2018–{OBSERVATION_YEAR}")

        total_specimens = source_count(source["TotalSpecimenIsolates"], filename=path.name, line_number=line_number, column="TotalSpecimenIsolates")
        tested = source_count(source["InterpretableAST"], filename=path.name, line_number=line_number, column="InterpretableAST")
        resistant = source_count(source["Resistant"], filename=path.name, line_number=line_number, column="Resistant")
        if total_specimens is not None and tested is not None and tested > total_specimens:
            raise ValueError(f"{path.name}:{line_number}: interpretable AST count exceeds total specimens")
        if tested is not None and resistant is not None and resistant > tested:
            raise ValueError(f"{path.name}:{line_number}: resistant count exceeds interpretable AST count")
        percentage = source_number(source["PercentResistant"])
        if percentage is not None and not 0 <= percentage <= 100:
            raise ValueError(f"{path.name}:{line_number}: resistance percentage is outside 0–100")
        if tested and resistant is not None and percentage is not None:
            count_percentage = 100 * resistant / tested
            if not math.isclose(percentage, count_percentage, rel_tol=0, abs_tol=1e-6):
                raise ValueError(f"{path.name}:{line_number}: trend percentage does not match source counts")

        observations.append(
            {
                "country_code": country_code,
                "country_name": country_name,
                "who_region": region,
                "reporting_year": row_year,
                "pathogen": row_pathogen,
                "antibiotic": row_antibiotic,
                "infection_type": mapped_infection,
                "tested_count": tested,
                "resistant_count": resistant,
                "intermediate_count": None,
                "susceptible_count": None,
                "denominator": tested,
                "resistance_percentage": percentage,
                "observation_type": "reported",
                "source_name": SOURCE_NAME,
                "source_url": SOURCE_URL,
                "source_row_id": f"{path.name}:{line_number}",
                "source_export": path.name,
                "original_source_measure": source["PercentResistant"],
            }
        )

    return filters, observations


def build_dataset(export_dir: Path, timeseries_dir: Path | None = None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    files = sorted(export_dir.glob("*.csv"))
    if not files:
        raise ValueError(f"No WHO GLASS CSV exports found in {export_dir}")

    observations: list[dict[str, Any]] = []
    export_metadata: list[dict[str, Any]] = []
    seen_keys: set[tuple[str, int, str, str, str]] = set()
    seen_filters: set[tuple[str, str]] = set()
    boxplot_combinations: set[tuple[str, str, str]] = set()
    for path in files:
        filters, records = parse_export(path)
        infection, pathogen = next(iter({(row["infection_type"], row["pathogen"]) for row in records}))
        filter_key = (infection, pathogen)
        if filter_key in seen_filters:
            raise ValueError(f"Duplicate source export for {infection} / {pathogen}")
        seen_filters.add(filter_key)
        for record in records:
            key = (
                record["country_code"],
                record["reporting_year"],
                record["pathogen"],
                record["antibiotic"],
                record["infection_type"],
            )
            if key in seen_keys:
                raise ValueError(f"Duplicate observation across exports: {key!r}")
            seen_keys.add(key)
            boxplot_combinations.add((record["infection_type"], record["pathogen"], record["antibiotic"]))
        observations.extend(records)
        export_metadata.append(
            {
                "filename": path.name,
                "sha256": sha256_file(path),
                "bytes": path.stat().st_size,
                "export_type": "selected-year country boxplots",
                "infection_type": infection,
                "pathogen": pathogen,
                "observation_count": len(records),
                "country_count": len({row["country_code"] for row in records}),
            }
        )

    timeseries_metadata: list[dict[str, Any]] = []
    timeseries_combinations: set[tuple[str, str, str]] = set()
    download_manifest_path = timeseries_dir / "download_manifest.json" if timeseries_dir else None
    download_manifest: dict[str, Any] = {}
    if download_manifest_path and download_manifest_path.is_file():
        download_manifest = json.loads(download_manifest_path.read_text(encoding="utf-8"))
    download_names = {entry["filename"]: entry.get("downloaded_filename") for entry in download_manifest.get("exports", [])}

    series_files = sorted(timeseries_dir.glob("*.csv")) if timeseries_dir and timeseries_dir.is_dir() else []
    if timeseries_dir and not series_files:
        raise ValueError(f"No WHO GLASS time-series CSV exports found in {timeseries_dir}")
    for path in series_files:
        filters, records = parse_timeseries_export(path)
        infection = filters["Infection type filter"]
        pathogen = filters["Bacterial pathogen filter"]
        antibiotic = filters["Antibiotic filter"]
        combo = (infection, pathogen, antibiotic)
        if combo in timeseries_combinations:
            raise ValueError(f"Duplicate WHO time-series export for {combo!r}")
        timeseries_combinations.add(combo)

        added_records: list[dict[str, Any]] = []
        for record in records:
            # The latest-year export has broader country coverage. Keep it for
            # combinations it includes, and use trend rows from 2018–2023.
            if record["reporting_year"] == OBSERVATION_YEAR and combo in boxplot_combinations:
                continue
            key = (
                record["country_code"],
                record["reporting_year"],
                record["pathogen"],
                record["antibiotic"],
                record["infection_type"],
            )
            if key in seen_keys:
                raise ValueError(f"Duplicate observation across WHO exports: {key!r}")
            seen_keys.add(key)
            observations.append(record)
            added_records.append(record)

        timeseries_metadata.append(
            {
                "filename": path.name,
                "downloaded_filename": download_names.get(path.name),
                "sha256": sha256_file(path),
                "bytes": path.stat().st_size,
                "export_type": "time series country rows",
                "infection_type": infection,
                "pathogen": pathogen,
                "antibiotic": antibiotic,
                "source_row_count": len(records),
                "observation_count_added": len(added_records),
                "country_count": len({row["country_code"] for row in added_records}),
            }
        )

    countries = sorted({row["country_code"] for row in observations})
    pathogens = sorted({row["pathogen"] for row in observations})
    antibiotics = sorted({row["antibiotic"] for row in observations})
    infections = sorted({row["infection_type"] for row in observations})
    years = sorted({row["reporting_year"] for row in observations})
    year_counts = {str(year): sum(row["reporting_year"] == year for row in observations) for year in years}
    manifest = {
        "dataset_name": SOURCE_NAME,
        "dataset_version": DATASET_VERSION,
        "source_url": SOURCE_URL,
        "attribution": ATTRIBUTION,
        "dashboard_refreshed_at": "2026-11-30",
        "retrieved_at": RETRIEVED_AT,
        "observation_years": years,
        "data_period_start": min(years),
        "data_period_end": max(years),
        "observation_counts_by_year": year_counts,
        "observation_type": "unadjusted, country-reported surveillance data",
        "observation_count": len(observations),
        "country_count": len(countries),
        "countries": countries,
        "pathogens": pathogens,
        "antibiotics": antibiotics,
        "infection_types": infections,
        "source_exports": export_metadata,
        "time_series_exports": timeseries_metadata,
        "data_handling": (
            "Original CSV exports are retained unchanged. The app bundle combines country-level "
            "2024 boxplot rows with WHO trend-chart country rows from 2018–2023. It does not "
            "recalculate, pool, model, or interpolate resistance values."
        ),
        "limitations": [
            "The dashboard refresh is from 2026, but the latest available country-reported AMR observations are for 2024; 2025 and 2026 resistance observations are not available in this release.",
            "This bundle's comparable trend exports start in 2018. The dashboard's broader GLASS reporting history includes 2016–2017, but those years are not in these chart exports.",
            "Historical trend rows include the countries meeting the WHO chart's reporting-continuity and minimum-sample conditions; they are not every country-year submission.",
            "The latest-year boxplot exports cover combinations available in the selected-year chart; the historical trend filters contain one additional combination.",
            "Countries report different sample sizes and coverage; missing reports are not zero resistance.",
            "This dataset is for surveillance exploration, not clinical decisions or treatment guidance.",
        ],
        "terms": "https://www.who.int/about/policies/publishing/data-policy/terms-and-conditions",
    }
    return observations, manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_EXPORT_DIR)
    parser.add_argument("--timeseries-dir", type=Path, default=DEFAULT_TIMESERIES_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    args = parser.parse_args()

    observations, manifest = build_dataset(args.input_dir, args.timeseries_dir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(observations, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    args.manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"Built {len(observations):,} country-level observations from "
        f"{len(manifest['source_exports']) + len(manifest['time_series_exports'])} WHO exports "
        f"({manifest['country_count']} countries, {len(manifest['pathogens'])} pathogens, "
        f"{len(manifest['antibiotics'])} antibiotics, {len(manifest['infection_types'])} infection types)."
    )
    print(f"App bundle: {args.output}")
    print(f"Source manifest: {args.manifest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
