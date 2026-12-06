"""Reviewed CLI import persistence. No public upload endpoint calls this service."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import AMRObservation, Antibiotic, Country, DataQualityIssue, DataSource, ImportBatch, InfectionType, Pathogen


def import_records(
    db: Session,
    records: list[dict],
    *,
    source_name: str,
    source_url: str | None,
    attribution: str,
    original_filename: str,
    checksum: str,
    dataset_version: str | None,
    retrieved_at: date | None,
    rejected_rows: list[dict],
) -> dict:
    if not records:
        raise ValueError("Cannot activate an import batch without any valid observations.")
    existing = db.scalar(select(ImportBatch).where(ImportBatch.source_checksum == checksum))
    if existing:
        db.query(ImportBatch).filter(ImportBatch.is_active.is_(True)).update({"is_active": False}, synchronize_session=False)
        existing.is_active = True
        db.commit()
        return {"imported": False, "activated_existing": True, "reason": "This exact file checksum was already imported; it is now the active dataset.", "batch_id": existing.id, "imported_at": existing.imported_at.isoformat()}
    db.query(ImportBatch).filter(ImportBatch.is_active.is_(True)).update({"is_active": False}, synchronize_session=False)
    source = DataSource(name=source_name, url=source_url, license_attribution=attribution)
    db.add(source)
    db.flush()
    years = [record["reporting_year"] for record in records]
    batch = ImportBatch(
        source_id=source.id,
        original_filename=original_filename,
        dataset_version=dataset_version,
        source_checksum=checksum,
        dataset_kind="official",
        is_active=True,
        data_period_start=min(years) if years else None,
        data_period_end=max(years) if years else None,
        retrieved_at=retrieved_at,
        row_count=len(records) + len(rejected_rows),
        valid_count=len(records),
        rejected_count=len(rejected_rows),
        validation_report={"warnings": sum(bool(row.get("quality_warnings")) for row in records), "rejected_rows": len(rejected_rows)},
    )
    db.add(batch)
    db.flush()
    seen_countries: set[str] = set()
    seen_pathogens: set[str] = set()
    seen_antibiotics: set[str] = set()
    seen_infections: set[str] = set()
    for row in records:
        code = row["country_code"]
        if code not in seen_countries:
            db.merge(Country(code=code, name=row["country_name"], who_region=row.get("who_region")))
            seen_countries.add(code)
        if row["pathogen"] not in seen_pathogens:
            db.merge(Pathogen(name=row["pathogen"]))
            seen_pathogens.add(row["pathogen"])
        if row["antibiotic"] not in seen_antibiotics:
            db.merge(Antibiotic(name=row["antibiotic"]))
            seen_antibiotics.add(row["antibiotic"])
        if row["infection_type"] not in seen_infections:
            db.merge(InfectionType(name=row["infection_type"]))
            seen_infections.add(row["infection_type"])
        source_columns = {key: value for key, value in row.items() if key not in {
            "country_code", "country_name", "reporting_year", "pathogen", "antibiotic", "infection_type",
            "tested_count", "resistant_count", "intermediate_count", "susceptible_count", "denominator",
            "resistance_percentage", "observation_type", "original_source_measure", "source_row_id", "quality_warnings", "_original_values",
        }}
        db.add(AMRObservation(
            country_code=code,
            reporting_year=row["reporting_year"],
            pathogen=row["pathogen"],
            antibiotic=row["antibiotic"],
            infection_type=row["infection_type"],
            tested_count=row.get("tested_count"),
            resistant_count=row.get("resistant_count"),
            intermediate_count=row.get("intermediate_count"),
            susceptible_count=row.get("susceptible_count"),
            denominator=row.get("denominator") if row.get("denominator") is not None else row.get("tested_count"),
            resistance_percentage=row.get("resistance_percentage"),
            observation_type=row.get("observation_type", "reported"),
            original_source_measure=row.get("original_source_measure"),
            source_id=source.id,
            import_batch_id=batch.id,
            source_row_id=str(row.get("source_row_id")) if row.get("source_row_id") is not None else None,
            metadata_json={"source_columns": row.get("_original_values", source_columns), "quality_warnings": row.get("quality_warnings", [])},
        ))
    for rejected in rejected_rows:
        for issue in rejected.get("issues", []):
            db.add(DataQualityIssue(import_batch_id=batch.id, source_row_id=rejected.get("source_row_id"), severity="error", issue_code="row_validation", message=issue, details={"values": rejected.get("values", {})}))
    db.commit()
    return {"imported": True, "batch_id": batch.id, "valid_records": len(records), "rejected_records": len(rejected_rows), "imported_at": batch.imported_at.isoformat()}
