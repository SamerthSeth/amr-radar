"""SQLAlchemy 2 models for source-aware aggregate AMR surveillance data."""

from datetime import date, datetime

from sqlalchemy import JSON, Boolean, CheckConstraint, Date, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Country(Base):
    __tablename__ = "countries"
    code: Mapped[str] = mapped_column(String(12), primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    who_region: Mapped[str | None] = mapped_column(String(80))


class Pathogen(Base):
    __tablename__ = "pathogens"
    name: Mapped[str] = mapped_column(String(160), primary_key=True)
    group_code: Mapped[str | None] = mapped_column(String(80))


class Antibiotic(Base):
    __tablename__ = "antibiotics"
    name: Mapped[str] = mapped_column(String(160), primary_key=True)
    class_name: Mapped[str | None] = mapped_column(String(160))


class InfectionType(Base):
    __tablename__ = "infection_types"
    name: Mapped[str] = mapped_column(String(160), primary_key=True)


class DataSource(Base):
    __tablename__ = "data_sources"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    url: Mapped[str | None] = mapped_column(Text)
    license_attribution: Mapped[str | None] = mapped_column(Text)


class ImportBatch(Base):
    __tablename__ = "import_batches"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("data_sources.id"), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(300), nullable=False)
    dataset_version: Mapped[str | None] = mapped_column(String(120))
    source_checksum: Mapped[str | None] = mapped_column(String(64), unique=True)
    dataset_kind: Mapped[str] = mapped_column(String(24), default="official", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    data_period_start: Mapped[int | None] = mapped_column(Integer)
    data_period_end: Mapped[int | None] = mapped_column(Integer)
    retrieved_at: Mapped[date | None] = mapped_column(Date)
    imported_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    row_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    valid_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    rejected_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    validation_report: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)


class AMRObservation(Base):
    __tablename__ = "amr_observations"
    __table_args__ = (
        CheckConstraint("reporting_year BETWEEN 1900 AND 2200", name="ck_observation_year"),
        CheckConstraint("resistance_percentage IS NULL OR (resistance_percentage >= 0 AND resistance_percentage <= 100)", name="ck_resistance_pct"),
        CheckConstraint("tested_count IS NULL OR tested_count >= 0", name="ck_tested_nonnegative"),
        CheckConstraint("resistant_count IS NULL OR resistant_count >= 0", name="ck_resistant_nonnegative"),
        UniqueConstraint("import_batch_id", "source_row_id", name="uq_batch_source_row"),
        Index("ix_observation_dimensions", "country_code", "reporting_year", "pathogen", "antibiotic", "infection_type"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    country_code: Mapped[str] = mapped_column(ForeignKey("countries.code"), nullable=False)
    reporting_year: Mapped[int] = mapped_column(Integer, nullable=False)
    pathogen: Mapped[str] = mapped_column(ForeignKey("pathogens.name"), nullable=False)
    antibiotic: Mapped[str] = mapped_column(ForeignKey("antibiotics.name"), nullable=False)
    infection_type: Mapped[str] = mapped_column(ForeignKey("infection_types.name"), nullable=False)
    tested_count: Mapped[int | None] = mapped_column(Integer)
    resistant_count: Mapped[int | None] = mapped_column(Integer)
    intermediate_count: Mapped[int | None] = mapped_column(Integer)
    susceptible_count: Mapped[int | None] = mapped_column(Integer)
    denominator: Mapped[int | None] = mapped_column(Integer)
    resistance_percentage: Mapped[float | None] = mapped_column(Float)
    lower_confidence_bound: Mapped[float | None] = mapped_column(Float)
    upper_confidence_bound: Mapped[float | None] = mapped_column(Float)
    coverage_per_million: Mapped[float | None] = mapped_column(Float)
    observation_type: Mapped[str] = mapped_column(String(40), default="reported", nullable=False)
    original_source_measure: Mapped[str | None] = mapped_column(String(300))
    source_id: Mapped[int] = mapped_column(ForeignKey("data_sources.id"), nullable=False)
    import_batch_id: Mapped[int] = mapped_column(ForeignKey("import_batches.id"), nullable=False)
    source_row_id: Mapped[str | None] = mapped_column(String(120))
    metadata_json: Mapped[dict] = mapped_column("metadata", JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class SurveillanceIndicator(Base):
    __tablename__ = "surveillance_indicators"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    country_code: Mapped[str] = mapped_column(ForeignKey("countries.code"), nullable=False)
    reporting_year: Mapped[int] = mapped_column(Integer, nullable=False)
    indicator_name: Mapped[str] = mapped_column(String(160), nullable=False)
    value: Mapped[float | None] = mapped_column(Float)
    source_id: Mapped[int] = mapped_column(ForeignKey("data_sources.id"), nullable=False)
    metadata_json: Mapped[dict] = mapped_column("metadata", JSON, default=dict, nullable=False)


class DataQualityIssue(Base):
    __tablename__ = "data_quality_issues"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    import_batch_id: Mapped[int] = mapped_column(ForeignKey("import_batches.id"), nullable=False)
    source_row_id: Mapped[str | None] = mapped_column(String(120))
    severity: Mapped[str] = mapped_column(String(24), nullable=False)
    issue_code: Mapped[str] = mapped_column(String(100), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)


class CandidateSignal(Base):
    __tablename__ = "candidate_signals"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    country_code: Mapped[str] = mapped_column(ForeignKey("countries.code"), nullable=False)
    pathogen: Mapped[str] = mapped_column(ForeignKey("pathogens.name"), nullable=False)
    antibiotic: Mapped[str] = mapped_column(ForeignKey("antibiotics.name"), nullable=False)
    infection_type: Mapped[str] = mapped_column(ForeignKey("infection_types.name"), nullable=False)
    algorithm_version: Mapped[str] = mapped_column(String(40), nullable=False)
    configuration: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    evidence: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class AnalysisConfiguration(Base):
    __tablename__ = "analysis_configurations"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    algorithm_version: Mapped[str] = mapped_column(String(40), nullable=False)
    parameters: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
