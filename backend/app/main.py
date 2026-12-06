from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .analytics import SignalConfig, assess_signal, wilson_interval, year_over_year
from .database import SessionLocal, engine, get_db
from .models import AMRObservation, Antibiotic, Base, Country, DataQualityIssue, DataSource, ImportBatch, InfectionType, Pathogen
from .schemas import HealthOut, ObservationPage
from .seed import seed_if_empty

app = FastAPI(title="AMR Radar API", version="0.1.0", description="Exploratory, data-quality-aware aggregate AMR surveillance API. Not clinical decision support.")
app.add_middleware(CORSMiddleware, allow_origins=[x.strip() for x in __import__("os").getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:4173").split(",")], allow_methods=["GET", "OPTIONS"], allow_headers=["*"])


@app.on_event("startup")
def initialize_database() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as session:
        seed_if_empty(session)


def active_query(statement):
    return statement.where(AMRObservation.import_batch_id.in_(select(ImportBatch.id).where(ImportBatch.is_active.is_(True))))


def active_dataset(db: Session) -> tuple[str, str, ImportBatch | None]:
    batch = db.scalar(select(ImportBatch).where(ImportBatch.is_active.is_(True)).order_by(ImportBatch.id.desc()))
    if batch is None:
        return "empty", "No dataset imported", None
    source = db.get(DataSource, batch.source_id)
    return batch.dataset_kind, source.name if source else "Unknown source", batch


def observation_query(db: Session, country_code=None, pathogen=None, antibiotic=None, infection_type=None, year_from=None, year_to=None, minimum_sample_size=None):
    query = active_query(select(AMRObservation))
    if country_code:
        query = query.where(AMRObservation.country_code == country_code.upper())
    if pathogen:
        query = query.where(AMRObservation.pathogen == pathogen)
    if antibiotic:
        query = query.where(AMRObservation.antibiotic == antibiotic)
    if infection_type:
        query = query.where(AMRObservation.infection_type == infection_type)
    if year_from is not None:
        query = query.where(AMRObservation.reporting_year >= year_from)
    if year_to is not None:
        query = query.where(AMRObservation.reporting_year <= year_to)
    if minimum_sample_size is not None:
        query = query.where(AMRObservation.tested_count >= minimum_sample_size)
    return query


def serialize_observation(row: AMRObservation, country_names: dict[str, str], sources: dict[int, DataSource]) -> dict:
    source = sources.get(row.source_id)
    denominator = row.denominator if row.denominator is not None else row.tested_count
    interval = (row.lower_confidence_bound, row.upper_confidence_bound) if row.lower_confidence_bound is not None and row.upper_confidence_bound is not None else wilson_interval(row.resistant_count, denominator) if row.resistant_count is not None else None
    return {
        "id": row.id, "country_code": row.country_code, "country_name": country_names.get(row.country_code, row.country_code),
        "reporting_year": row.reporting_year, "pathogen": row.pathogen, "antibiotic": row.antibiotic,
        "infection_type": row.infection_type, "tested_count": row.tested_count, "resistant_count": row.resistant_count,
        "intermediate_count": row.intermediate_count, "susceptible_count": row.susceptible_count,
        "denominator": row.denominator, "resistance_percentage": row.resistance_percentage,
        "confidence_interval_95": interval,
        "confidence_interval_method": "source" if row.lower_confidence_bound is not None and row.upper_confidence_bound is not None else "wilson" if interval else None,
        "observation_type": row.observation_type, "source_name": source.name if source else "Unknown",
        "source_url": source.url if source else None, "source_row_id": row.source_row_id,
    }


def serialize_many(db: Session, rows: list[AMRObservation]) -> list[dict]:
    if not rows:
        return []
    country_codes = {row.country_code for row in rows}
    source_ids = {row.source_id for row in rows}
    country_names = {country.code: country.name for country in db.scalars(select(Country).where(Country.code.in_(country_codes)))}
    sources = {source.id: source for source in db.scalars(select(DataSource).where(DataSource.id.in_(source_ids)))}
    return [serialize_observation(row, country_names, sources) for row in rows]


@app.get("/api/v1/health", response_model=HealthOut)
def health(db: Annotated[Session, Depends(get_db)]):
    mode, _name, _batch = active_dataset(db)
    return {"status": "ok", "database": "connected", "data_mode": mode, "generated_at": datetime.now(timezone.utc)}


@app.get("/api/v1/metadata/filters")
def filters(db: Annotated[Session, Depends(get_db)]):
    mode, dataset_name, _batch = active_dataset(db)
    country_codes = list(db.scalars(active_query(select(AMRObservation.country_code).distinct().order_by(AMRObservation.country_code))))
    country_rows = db.scalars(select(Country).where(Country.code.in_(country_codes)).order_by(Country.name)).all() if country_codes else []
    return {
        "countries": [{"code": c.code, "name": c.name} for c in country_rows],
        "pathogens": list(db.scalars(active_query(select(AMRObservation.pathogen).distinct().order_by(AMRObservation.pathogen)))),
        "antibiotics": list(db.scalars(active_query(select(AMRObservation.antibiotic).distinct().order_by(AMRObservation.antibiotic)))),
        "infection_types": list(db.scalars(active_query(select(AMRObservation.infection_type).distinct().order_by(AMRObservation.infection_type)))),
        "years": list(db.scalars(active_query(select(AMRObservation.reporting_year).distinct().order_by(AMRObservation.reporting_year)))),
        "regions_available": bool(country_rows) and all(country.who_region for country in country_rows),
        "data_mode": mode,
        "dataset_name": dataset_name,
    }


@app.get("/api/v1/overview")
def overview(db: Annotated[Session, Depends(get_db)]):
    mode, dataset_name, active_batch_record = active_dataset(db)
    observations = db.scalar(active_query(select(func.count()).select_from(AMRObservation))) or 0
    country_count = db.scalar(active_query(select(func.count(func.distinct(AMRObservation.country_code))))) or 0
    years = list(db.scalars(active_query(select(AMRObservation.reporting_year).distinct().order_by(AMRObservation.reporting_year))))
    pathogens = db.scalar(active_query(select(func.count(func.distinct(AMRObservation.pathogen))))) or 0
    antibiotics = db.scalar(active_query(select(func.count(func.distinct(AMRObservation.antibiotic))))) or 0
    latest = active_batch_record.imported_at if active_batch_record else None
    coverage = []
    country_codes = list(db.scalars(active_query(select(AMRObservation.country_code).distinct())))
    for country in db.scalars(select(Country).where(Country.code.in_(country_codes)).order_by(Country.name)) if country_codes else []:
        q = active_query(select(func.count(AMRObservation.id), func.count(func.distinct(AMRObservation.reporting_year))).where(AMRObservation.country_code == country.code))
        count, year_count = db.execute(q).one()
        coverage.append({"code": country.code, "name": country.name, "observations": count, "reporting_years": year_count})
    year_counts_query = active_query(select(AMRObservation.reporting_year, func.count(AMRObservation.id)).group_by(AMRObservation.reporting_year).order_by(AMRObservation.reporting_year))
    year_counts = db.execute(year_counts_query).all()
    quality = quality_summary(db)
    return {"data_mode": mode, "dataset_name": dataset_name, "observation_count": observations, "country_count": country_count, "years": years,
            "pathogen_count": pathogens, "antibiotic_count": antibiotics, "latest_imported_at": latest.isoformat() if latest else None,
            "coverage": coverage, "year_counts": [{"year": y, "count": c} for y, c in year_counts], "quality": quality,
            "signal_count": len([x for x in make_signals(db) if x["flagged"]])}


@app.get("/api/v1/observations", response_model=ObservationPage)
def observations(
    db: Annotated[Session, Depends(get_db)],
    country_code: str | None = None, pathogen: str | None = None, antibiotic: str | None = None,
    infection_type: str | None = None, year_from: int | None = Query(default=None, ge=1900, le=2200),
    year_to: int | None = Query(default=None, ge=1900, le=2200), minimum_sample_size: int | None = Query(default=None, ge=0),
    page: int = Query(default=1, ge=1), page_size: int = Query(default=100, ge=1, le=500),
):
    if year_from and year_to and year_from > year_to:
        raise HTTPException(status_code=422, detail="year_from must be less than or equal to year_to")
    query = observation_query(db, country_code, pathogen, antibiotic, infection_type, year_from, year_to, minimum_sample_size)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(query.order_by(AMRObservation.reporting_year, AMRObservation.country_code, AMRObservation.pathogen).offset((page - 1) * page_size).limit(page_size)).all()
    mode, dataset_name, _batch = active_dataset(db)
    source = db.get(DataSource, _batch.source_id) if _batch else None
    return {"items": serialize_many(db, rows), "total": total, "page": page, "page_size": page_size, "data_mode": mode, "dataset_name": dataset_name,
            "imported_at": _batch.imported_at.isoformat() if _batch else None,
            "dataset_version": _batch.dataset_version if _batch else None,
            "original_filename": _batch.original_filename if _batch else None,
            "retrieved_at": _batch.retrieved_at.isoformat() if _batch and _batch.retrieved_at else None,
            "source_url": source.url if source else None,
            "license_attribution": source.license_attribution if source else None,
            "data_period_start": _batch.data_period_start if _batch else None,
            "data_period_end": _batch.data_period_end if _batch else None}


@app.get("/api/v1/countries")
def countries(db: Annotated[Session, Depends(get_db)], search: str | None = None):
    mode, dataset_name, _batch = active_dataset(db)
    codes = list(db.scalars(active_query(select(AMRObservation.country_code).distinct())))
    query = select(Country).where(Country.code.in_(codes)).order_by(Country.name)
    if search:
        query = query.where(Country.name.ilike(f"%{search}%"))
    out = []
    for country in db.scalars(query):
        summary_query = active_query(select(func.count(AMRObservation.id), func.min(AMRObservation.reporting_year), func.max(AMRObservation.reporting_year)).where(AMRObservation.country_code == country.code))
        count, first, last = db.execute(summary_query).one()
        out.append({"code": country.code, "name": country.name, "who_region": country.who_region, "observations": count, "first_year": first, "last_year": last})
    return {"items": out, "data_mode": mode, "dataset_name": dataset_name}


@app.get("/api/v1/countries/{country_code}")
def country_profile(country_code: str, db: Annotated[Session, Depends(get_db)]):
    country = db.get(Country, country_code.upper())
    if not country:
        raise HTTPException(status_code=404, detail="Country code not found in the active dataset")
    rows = db.scalars(active_query(select(AMRObservation).where(AMRObservation.country_code == country.code).order_by(AMRObservation.reporting_year))).all()
    years = sorted({r.reporting_year for r in rows})
    all_years = list(db.scalars(active_query(select(AMRObservation.reporting_year).distinct().order_by(AMRObservation.reporting_year))))
    mode, dataset_name, _batch = active_dataset(db)
    return {"country": {"code": country.code, "name": country.name, "who_region": country.who_region}, "years": years,
            "missing_reporting_years": sorted(set(all_years) - set(years)), "pathogens": sorted({r.pathogen for r in rows}),
            "antibiotics": sorted({r.antibiotic for r in rows}), "infection_types": sorted({r.infection_type for r in rows}),
            "observations": serialize_many(db, rows), "data_mode": mode, "dataset_name": dataset_name}


@app.get("/api/v1/pathogens")
def pathogens(db: Annotated[Session, Depends(get_db)]):
    mode, dataset_name, _batch = active_dataset(db)
    items = []
    names = list(db.scalars(active_query(select(AMRObservation.pathogen).distinct().order_by(AMRObservation.pathogen))))
    for name in names:
        country_query = active_query(select(AMRObservation.country_code).where(AMRObservation.pathogen == name).distinct())
        antibiotic_query = active_query(select(AMRObservation.antibiotic).where(AMRObservation.pathogen == name).distinct().order_by(AMRObservation.antibiotic))
        count_query = active_query(select(func.count(AMRObservation.id)).where(AMRObservation.pathogen == name))
        items.append({"name": name, "countries": list(db.scalars(country_query)), "antibiotics": list(db.scalars(antibiotic_query)), "observation_count": db.scalar(count_query)})
    return {"items": items, "data_mode": mode, "dataset_name": dataset_name}


@app.get("/api/v1/pathogens/{pathogen_id}")
def pathogen_detail(pathogen_id: str, db: Annotated[Session, Depends(get_db)], antibiotic: str | None = None):
    if pathogen_id not in set(db.scalars(active_query(select(AMRObservation.pathogen).distinct()))):
        raise HTTPException(status_code=404, detail="Pathogen not found in the active dataset")
    query = active_query(select(AMRObservation).where(AMRObservation.pathogen == pathogen_id))
    if antibiotic:
        query = query.where(AMRObservation.antibiotic == antibiotic)
    rows = db.scalars(query.order_by(AMRObservation.reporting_year)).all()
    mode, dataset_name, _batch = active_dataset(db)
    return {"name": pathogen_id, "antibiotics": sorted({r.antibiotic for r in rows}), "countries": sorted({r.country_code for r in rows}),
            "observations": serialize_many(db, rows), "data_mode": mode, "dataset_name": dataset_name}


def make_signals(db: Session):
    statement = active_query(
        select(
            AMRObservation.country_code, AMRObservation.pathogen, AMRObservation.antibiotic,
            AMRObservation.infection_type, AMRObservation.reporting_year,
            func.avg(AMRObservation.resistance_percentage), func.max(AMRObservation.tested_count),
            func.count(AMRObservation.id),
        ).group_by(
            AMRObservation.country_code, AMRObservation.pathogen, AMRObservation.antibiotic,
            AMRObservation.infection_type, AMRObservation.reporting_year,
        ).order_by(AMRObservation.reporting_year)
    )
    rows = db.execute(statement).all()
    groups = {}
    duplicate_groups = set()
    for country_code, pathogen, antibiotic, infection_type, year, percentage, tested_count, row_count in rows:
        key = (country_code, pathogen, antibiotic, infection_type)
        groups.setdefault(key, []).append({"year": year, "resistance_percentage": percentage, "tested_count": tested_count})
        if row_count > 1:
            duplicate_groups.add(key)
    output = []
    country_names = {country.code: country.name for country in db.scalars(select(Country))}
    for key, series in groups.items():
        if key in duplicate_groups:
            continue
        result = assess_signal(series, SignalConfig())
        if result.get("eligible") and result.get("flagged"):
            output.append({"country_code": key[0], "country_name": country_names.get(key[0], key[0]), "pathogen": key[1], "antibiotic": key[2], "infection_type": key[3], "series": year_over_year(series), **result})
    return output


@app.get("/api/v1/signals")
def signals(db: Annotated[Session, Depends(get_db)], country_code: str | None = None, pathogen: str | None = None):
    items = make_signals(db)
    if country_code:
        items = [x for x in items if x["country_code"] == country_code.upper()]
    if pathogen:
        items = [x for x in items if x["pathogen"] == pathogen]
    mode, dataset_name, _batch = active_dataset(db)
    return {"items": items, "candidate_only": True, "algorithm_version": "robust-change-v1", "data_mode": mode, "dataset_name": dataset_name}


def quality_summary(db: Session):
    total = db.scalar(active_query(select(func.count(AMRObservation.id)))) or 0
    missing_sample = db.scalar(active_query(select(func.count(AMRObservation.id)).where(AMRObservation.tested_count.is_(None)))) or 0
    missing_pct = db.scalar(active_query(select(func.count(AMRObservation.id)).where(AMRObservation.resistance_percentage.is_(None)))) or 0
    coverage = round(100 * (1 - missing_pct / total), 1) if total else 0
    sample_availability = round(100 * (1 - missing_sample / total), 1) if total else 0
    duplicate_query = active_query(select(AMRObservation.country_code, AMRObservation.reporting_year, AMRObservation.pathogen, AMRObservation.antibiotic, AMRObservation.infection_type, func.count(AMRObservation.id)).group_by(AMRObservation.country_code, AMRObservation.reporting_year, AMRObservation.pathogen, AMRObservation.antibiotic, AMRObservation.infection_type).having(func.count(AMRObservation.id) > 1))
    duplicate_groups = db.execute(duplicate_query).all()
    components = {"measurement_completeness": coverage, "sample_size_availability": sample_availability, "duplicate_free": 100.0 if not duplicate_groups else 0.0}
    return {"quality_score": round(sum(components.values()) / len(components), 1), "components": components, "observation_count": total,
            "missing_sample_count": missing_sample, "missing_measurement_count": missing_pct, "duplicate_groups": len(duplicate_groups),
            "label": "AMR Radar assessment; not an official WHO rating"}


@app.get("/api/v1/data-quality/summary")
def data_quality(db: Annotated[Session, Depends(get_db)]):
    summary = quality_summary(db)
    mode, dataset_name, active_batch_record = active_dataset(db)
    years = list(db.scalars(active_query(select(AMRObservation.reporting_year).distinct().order_by(AMRObservation.reporting_year))))
    availability = []
    active_codes = list(db.scalars(active_query(select(AMRObservation.country_code).distinct())))
    for country in db.scalars(select(Country).where(Country.code.in_(active_codes)).order_by(Country.name)) if active_codes else []:
        present_query = active_query(select(AMRObservation.reporting_year).where(AMRObservation.country_code == country.code).distinct())
        present = set(db.scalars(present_query))
        availability.append({"country_code": country.code, "country_name": country.name, "years": [{"year": year, "available": year in present} for year in years]})
    import_batches = []
    for batch, source_name, source_url in db.execute(select(ImportBatch, DataSource.name, DataSource.url).join(DataSource, ImportBatch.source_id == DataSource.id).order_by(ImportBatch.imported_at.desc())):
        import_batches.append({"id": batch.id, "filename": batch.original_filename, "version": batch.dataset_version, "dataset_kind": batch.dataset_kind,
                              "is_active": batch.is_active, "source_name": source_name, "source_url": source_url,
                              "period_start": batch.data_period_start, "period_end": batch.data_period_end,
                              "retrieved_at": batch.retrieved_at.isoformat() if batch.retrieved_at else None,
                              "rows": batch.row_count, "valid": batch.valid_count, "rejected": batch.rejected_count,
                              "imported_at": batch.imported_at.isoformat()})
    active_issues = db.scalar(select(func.count(DataQualityIssue.id)).where(DataQualityIssue.import_batch_id == active_batch_record.id)) if active_batch_record else 0
    return {**summary, "years": years, "availability": availability, "import_batches": import_batches, "active_import_issue_count": active_issues,
            "data_mode": mode, "dataset_name": dataset_name}


@app.get("/api/v1/data-quality/report")
def quality_report(db: Annotated[Session, Depends(get_db)]):
    return data_quality(db)


@app.get("/api/v1/methodology")
def methodology():
    return {"data_semantics": "Reported crude surveillance observations are distinct from modelled estimates.",
            "missingness": "Absent values remain null; missing reporting is not zero resistance and values are not interpolated.",
            "confidence_intervals": "Wilson score intervals are available only when resistant counts and valid denominators are present.",
            "signals": "Candidate signals compare the latest eligible value with a historical median and MAD-scaled deviation. They do not establish causation or outbreaks.",
            "quality_score": "Equal-weight mean of measurement completeness, sample-size availability, and duplicate-free component percentages; AMR Radar assessment only.",
            "limitations": ["The bundled WHO GLASS comparable trend exports cover 2018–2024, not the full 2016–2024 dashboard history. WHO has not published 2025 or 2026 AMR observation values in this dashboard refresh.", "Country comparisons depend on reporting coverage, definitions, and sample sizes.", "The separate synthetic development fixture is fictional and must not be cited.", "This platform is exploratory research software, not clinical decision support."]}


@app.get("/api/v1/export/observations")
def export_observations(db: Annotated[Session, Depends(get_db)], country_code: str | None = None, pathogen: str | None = None,
                        antibiotic: str | None = None, infection_type: str | None = None, year_from: int | None = None,
                        year_to: int | None = None, minimum_sample_size: int | None = None):
    query = observation_query(db, country_code, pathogen, antibiotic, infection_type, year_from, year_to, minimum_sample_size).order_by(AMRObservation.reporting_year)
    output = io.StringIO()
    mode, dataset_name, _batch = active_dataset(db)
    output.write("# SYNTHETIC DEMO DATA — NOT OFFICIAL WHO SURVEILLANCE DATA\n" if mode == "synthetic_demo" else f"# Active reported source dataset: {dataset_name}; not modelled estimates\n")
    writer = csv.DictWriter(output, fieldnames=["id", "country_code", "country_name", "reporting_year", "pathogen", "antibiotic", "infection_type", "tested_count", "resistant_count", "intermediate_count", "susceptible_count", "denominator", "resistance_percentage", "confidence_interval_95", "confidence_interval_method", "observation_type", "source_name", "source_url", "source_row_id"])
    writer.writeheader()
    rows = db.scalars(query).all()
    for row in serialize_many(db, rows):
        writer.writerow(row)
    output.seek(0)
    filename = "amr-radar-demo-observations.csv" if mode == "synthetic_demo" else "amr-radar-reported-observations.csv"
    return StreamingResponse(iter([output.getvalue()]), media_type="text/csv", headers={"Content-Disposition": f"attachment; filename={filename}"})
