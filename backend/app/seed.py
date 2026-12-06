"""Load the configured bundled dataset into an empty local database."""

import json
import os
from datetime import date
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import AMRObservation, Antibiotic, Country, DataSource, ImportBatch, InfectionType, Pathogen

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_PATH = REPO_ROOT / "data/sample/synthetic_demo.json"
SEED_DATA_KIND = os.getenv("SEED_DATA_KIND", "synthetic_demo")
SEED_DATA_PATH = Path(os.getenv("SEED_DATA_PATH", os.getenv("DEMO_DATA_PATH", DEFAULT_DATA_PATH)))
if not SEED_DATA_PATH.is_absolute():
    SEED_DATA_PATH = REPO_ROOT / SEED_DATA_PATH

OFFICIAL_SOURCE_NAME = "WHO GLASS AMR (2018–2024 observations; 2026 dashboard refresh)"
OFFICIAL_SOURCE_URL = "https://worldhealthorg.shinyapps.io/glass-dashboard/"
OFFICIAL_ATTRIBUTION = (
    "World Health Organization (WHO), Global Antimicrobial Resistance and Use Surveillance System "
    "(GLASS), country-reported unadjusted observations for 2018–2024; latest observation year 2024; "
    "dashboard refreshed 30 November 2026. "
    "Retrieved 6 December 2026. Credit WHO and reporting countries; no WHO endorsement is implied. "
    "Reuse is subject to the WHO data policy and terms and conditions."
)


def seed_if_empty(db: Session) -> None:
    if SEED_DATA_KIND not in {"synthetic_demo", "official"}:
        raise ValueError("SEED_DATA_KIND must be 'synthetic_demo' or 'official'.")

    existing_count = db.scalar(select(func.count()).select_from(AMRObservation)) or 0
    if existing_count:
        active_batch = db.scalar(select(ImportBatch).where(ImportBatch.is_active.is_(True)).order_by(ImportBatch.id.desc()))
        # Upgrade an earlier bundled demo or official release while preserving its
        # rows as an inactive batch. Never replace a manually imported dataset.
        bundled_release = active_batch is not None and (
            active_batch.dataset_kind == "synthetic_demo"
            or (
                active_batch.dataset_kind == "official"
                and active_batch.original_filename == "WHO GLASS 2024 dashboard export bundle (10 files)"
            )
        )
        if SEED_DATA_KIND != "official" or not bundled_release:
            return
        active_batch.is_active = False
        db.flush()

    records = json.loads(SEED_DATA_PATH.read_text(encoding="utf-8"))
    if not isinstance(records, list) or not records:
        raise ValueError(f"Seed dataset must be a non-empty JSON array: {SEED_DATA_PATH}")
    is_official = SEED_DATA_KIND == "official"
    source_name = OFFICIAL_SOURCE_NAME if is_official else "Synthetic demonstration fixture"
    source_url = OFFICIAL_SOURCE_URL if is_official else None
    attribution = OFFICIAL_ATTRIBUTION if is_official else "Generated fictional aggregate data; not WHO data."
    dataset_version = os.getenv("SEED_DATASET_VERSION", "Dashboard refresh 2026-11-30; comparable trend exports 2018-2024" if is_official else "demo-1.0")
    original_filename = os.getenv("SEED_ORIGINAL_FILENAME", "WHO GLASS dashboard exports (103 files)" if is_official else SEED_DATA_PATH.name)
    retrieved_at_text = os.getenv("SEED_DATA_RETRIEVED_AT", "2026-12-06" if is_official else "")
    retrieved_at = date.fromisoformat(retrieved_at_text) if retrieved_at_text else None

    countries: dict[str, dict[str, str | None]] = {}
    for row in records:
        country = {"name": row["country_name"], "who_region": row.get("who_region")}
        if row["country_code"] in countries and countries[row["country_code"]] != country:
            raise ValueError(f"Conflicting country metadata for {row['country_code']} in {SEED_DATA_PATH}")
        countries[row["country_code"]] = country
    for code, values in countries.items():
        db.merge(Country(code=code, name=values["name"], who_region=values["who_region"]))
    for name in sorted({r["pathogen"] for r in records}):
        db.merge(Pathogen(name=name))
    for name in sorted({r["antibiotic"] for r in records}):
        db.merge(Antibiotic(name=name))
    for name in sorted({r["infection_type"] for r in records}):
        db.merge(InfectionType(name=name))
    source = DataSource(name=source_name, url=source_url, license_attribution=attribution)
    db.add(source)
    db.flush()
    years = [r["reporting_year"] for r in records]
    source_exports = sorted({row.get("source_export") for row in records if row.get("source_export")})
    batch = ImportBatch(
        source_id=source.id,
        original_filename=original_filename,
        dataset_version=dataset_version,
        data_period_start=min(years),
        data_period_end=max(years),
        retrieved_at=retrieved_at,
        row_count=len(records),
        valid_count=len(records),
        rejected_count=0,
        dataset_kind=SEED_DATA_KIND,
        is_active=True,
        validation_report={"mode": SEED_DATA_KIND, "source_exports": source_exports},
    )
    db.add(batch)
    db.flush()
    for index, row in enumerate(records, start=1):
        db.add(AMRObservation(
            country_code=row["country_code"], reporting_year=row["reporting_year"], pathogen=row["pathogen"],
            antibiotic=row["antibiotic"], infection_type=row["infection_type"], tested_count=row.get("tested_count"),
            resistant_count=row.get("resistant_count"), intermediate_count=row.get("intermediate_count"),
            susceptible_count=row.get("susceptible_count"), denominator=row.get("denominator"),
            resistance_percentage=row.get("resistance_percentage"), observation_type=row.get("observation_type", "synthetic_demo"),
            original_source_measure=row.get("original_source_measure", str(row.get("resistance_percentage")) if row.get("resistance_percentage") is not None else None),
            source_id=source.id, import_batch_id=batch.id,
            source_row_id=str(row.get("source_row_id") or index),
            metadata_json={
                "synthetic": not is_official,
                "who_region": row.get("who_region"),
                "source_export": row.get("source_export"),
            },
        ))
    db.commit()
