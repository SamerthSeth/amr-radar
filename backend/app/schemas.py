from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ObservationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    country_code: str
    country_name: str
    reporting_year: int
    pathogen: str
    antibiotic: str
    infection_type: str
    tested_count: int | None = None
    resistant_count: int | None = None
    intermediate_count: int | None = None
    susceptible_count: int | None = None
    denominator: int | None = None
    resistance_percentage: float | None = Field(default=None, ge=0, le=100)
    confidence_interval_95: tuple[float, float] | None = None
    confidence_interval_method: str | None = None
    observation_type: str
    source_name: str
    source_url: str | None = None


class HealthOut(BaseModel):
    status: str
    database: str
    data_mode: str
    generated_at: datetime


class ObservationPage(BaseModel):
    items: list[ObservationOut]
    total: int
    page: int
    page_size: int
    data_mode: str
    dataset_name: str
    imported_at: str | None = None
    dataset_version: str | None = None
    original_filename: str | None = None
    retrieved_at: str | None = None
    source_url: str | None = None
    license_attribution: str | None = None
    data_period_start: int | None = None
    data_period_end: int | None = None
