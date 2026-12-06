"""Load the clearly labelled, fictional demo fixture into an empty local database."""

import json
import os
from datetime import date
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import AMRObservation, Antibiotic, Country, DataSource, ImportBatch, InfectionType, Pathogen

REPO_ROOT = Path(__file__).resolve().parents[2]
DEMO_PATH = Path(os.getenv("DEMO_DATA_PATH", REPO_ROOT / "data/sample/synthetic_demo.json"))


def seed_if_empty(db: Session) -> None:
    if db.scalar(select(func.count()).select_from(AMRObservation)):
        return
    records = json.loads(DEMO_PATH.read_text(encoding="utf-8"))
    countries = {}
    for row in records:
        countries[row["country_code"]] = row["country_name"]
    for code, name in countries.items():
        db.merge(Country(code=code, name=name, who_region=None))
    for name in sorted({r["pathogen"] for r in records}):
        db.merge(Pathogen(name=name))
    for name in sorted({r["antibiotic"] for r in records}):
        db.merge(Antibiotic(name=name))
    for name in sorted({r["infection_type"] for r in records}):
        db.merge(InfectionType(name=name))
    source = DataSource(name="Synthetic demonstration fixture", url=None, license_attribution="Generated fictional aggregate data; not WHO data.")
    db.add(source)
    db.flush()
    years = [r["reporting_year"] for r in records]
    batch = ImportBatch(source_id=source.id, original_filename=DEMO_PATH.name, dataset_version="demo-1.0", data_period_start=min(years), data_period_end=max(years), retrieved_at=None, row_count=len(records), valid_count=len(records), rejected_count=0, dataset_kind="synthetic_demo", is_active=True, validation_report={"mode": "synthetic_demo"})
    db.add(batch)
    db.flush()
    for index, row in enumerate(records, start=1):
        db.add(AMRObservation(
            country_code=row["country_code"], reporting_year=row["reporting_year"], pathogen=row["pathogen"],
            antibiotic=row["antibiotic"], infection_type=row["infection_type"], tested_count=row.get("tested_count"),
            resistant_count=row.get("resistant_count"), intermediate_count=row.get("intermediate_count"),
            susceptible_count=row.get("susceptible_count"), denominator=row.get("denominator"),
            resistance_percentage=row.get("resistance_percentage"), observation_type="synthetic_demo",
            original_source_measure=str(row.get("resistance_percentage")) if row.get("resistance_percentage") is not None else None,
            source_id=source.id, import_batch_id=batch.id, source_row_id=str(index), metadata_json={"synthetic": True},
        ))
    db.commit()
