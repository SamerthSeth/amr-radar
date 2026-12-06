# AMR Radar

**Open-source global antimicrobial resistance surveillance intelligence.** AMR Radar is designed to help researchers and public-health analysts explore reported AMR observations, surveillance coverage, and data-quality limitations in one transparent workspace.

[![Open AMR Radar in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/SamerthSeth/amr-radar?quickstart=1)

> **WHO GLASS data included:** 19,706 country-level observations across 115 countries and areas, 7 pathogen groups, 23 antibiotics, and 4 infection types. This comparable trend bundle covers **2018–2024**; its latest observation year is 2024. WHO refreshed its dashboard on 30 November 2026, but that does not make 2025 or 2026 AMR observations available.

## Why this project

Antimicrobial resistance (AMR) is the ability of microorganisms to survive or grow despite exposure to medicines designed to inhibit or kill them. Public surveillance data can help show which pathogen–antibiotic observations are reported and where coverage is missing. A change in a reported percentage does not automatically mean an emerging threat: sample counts, reporting continuity, testing methods, and comparability matter.

AMR Radar adds an explicit analytical layer to surveillance data. It distinguishes reported observations from modelled estimates, keeps missing values missing, exposes data-quality components, and labels unusual patterns as **candidate signals** that require expert review.

## MVP features

- Overview cards computed from the active dataset and a map showing where WHO reports data.
- Global explorer with country, pathogen, antibiotic, infection-type, year-range, and minimum-sample filters; trend summaries, country comparison, pathogen–antibiotic matrix, record table, and filtered CSV export.
- Pathogen explorer, searchable country profiles, and up-to-five country coverage comparison.
- Candidate signal monitor with eligibility, threshold, historical baseline, sample count, algorithm version, and suggested follow-up.
- Surveillance quality page with country/year availability matrix, missingness counts, duplicates, and a component-based AMR Radar score.
- Methodology/about pages with source references, limitations, and responsible-use notes.
- CSV/XLSX profiling, suggested schema mappings, validation reports, and CLI import/export tools.
- FastAPI REST API, SQLAlchemy 2 models, Alembic migration, SQLite local default, PostgreSQL Compose setup, and frontend/backend CI workflows.

The UI starts from the bundled WHO GLASS 2018–2024 observations if the API is unavailable. When connected, it reads the active dataset and import metadata from the FastAPI API. The fictional synthetic fixture remains in the repository for tests and development only; it is not mixed with WHO observations. If signal retrieval fails, the frontend calculates fallback signals from the currently loaded dataset.

## Screenshots

The frontend has been smoke-tested in a browser against the bundled fixture, including filtering, country profiles, signal evidence, and the CSV action. Screenshot images are not packaged yet. The current workspace environment does not include a usable Python runtime or Docker, so the backend could not be started for an integrated screenshot.

## Architecture

```mermaid
flowchart LR
  Browser[React + TypeScript + Vite] -->|REST / JSON| API[FastAPI]
  Browser -->|API unavailable| Bundle[Bundled WHO GLASS 2018–2024 observations]
  API --> ORM[SQLAlchemy 2]
  ORM --> DB[(SQLite local / PostgreSQL Compose)]
  WHO[Manual WHO GLASS export] --> Inspect[CSV/XLSX inspection + mapping]
  Inspect --> Validate[Validation report]
  Validate --> Import[Reviewed import workflow]
  Import --> DB
  API --> Analytics[Descriptive statistics + candidate signals]
```

## Technology

- Frontend: React, TypeScript, Vite, Tailwind CSS, React Router, Recharts, Lucide.
- Backend: Python, FastAPI, Pydantic, SQLAlchemy 2, Alembic.
- Data: PostgreSQL in Docker Compose; SQLite for a local no-service run; pandas, NumPy, OpenPyXL for ingestion and analysis.
- Tests: Vitest, React Testing Library, pytest.

## Quick start

### Run from GitHub (no terminal commands)

Click the **Open AMR Radar in GitHub Codespaces** button above and create a Codespace when GitHub prompts you. Wait for setup to finish: it installs the app, starts it, and opens the preview automatically. You do not need to type commands or install anything on your computer. The preview uses the bundled WHO GLASS observations and does not need the API. A GitHub account is required, and Codespaces use is subject to GitHub's monthly usage allowance.

### Run on Windows

Install Node.js 22 or newer, then double-click `run-demo.bat`. A terminal opens the preview URL; keep that window open while using the site.

### Frontend-only preview

Requires Node.js 22 or newer. This runs the interface against the bundled WHO GLASS observations.

```powershell
cd frontend
npm install
npm run dev
```

Open the Vite URL printed in the terminal (normally `http://localhost:5173`).

### FastAPI with local SQLite

Requires Python 3.12 or newer.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
cd backend
uvicorn app.main:app --reload
```

By default, a local API run creates its SQLite tables and seeds the fictional fixture. To seed the official snapshot instead, set the bundle path and dataset kind before starting it:

```powershell
$env:SEED_DATA_KIND = "official"
$env:SEED_DATA_PATH = "frontend/public/glass_amr_2018_2024.json"
$env:SEED_DATA_RETRIEVED_AT = "2026-12-06"
cd backend
uvicorn app.main:app --reload
```

Browse `http://localhost:8000/docs` for OpenAPI docs and `http://localhost:8000/api/v1/health` for health status. Start the frontend in another terminal with `npm run dev`; it prefers the API and uses the same official bundle if the API is unreachable.

### Docker Compose with PostgreSQL

Requires Docker Desktop / Docker Engine and Compose.

```powershell
docker compose up --build
```

Open `http://localhost:8080`; the API is exposed at `http://localhost:8000`. The backend seeds the WHO GLASS snapshot on first startup and refreshes databases using the previous bundled release or the synthetic starter data. Manually imported datasets are preserved. For any shared deployment, set a unique `POSTGRES_PASSWORD` and review CORS, secrets, backups, and TLS configuration first.

## Environment

Copy `.env.example` to `.env` for local configuration. `DATABASE_URL` defaults to SQLite in the API if unset. `VITE_API_BASE_URL` defaults to `http://localhost:8000`. Raw downloaded files under `data/raw/` and processed reports under `data/processed/` are ignored by Git.

## Data import workflow

AMR Radar does not assume an undocumented WHO API and does not scrape private dashboard endpoints. The repository contains WHO GLASS latest-year chart exports plus 93 country trend-chart exports used to build the multi-year bundle. The parser is:

```powershell
python scripts/import_who_glass_exports.py
```

This preserves the latest-year country rows and adds eligible historical country trend rows from the WHO chart exports, checks that source counts and percentages agree, and writes the app bundle and source manifest. The downloaded exports remain unchanged under `data/official/who_glass_2024/`. The comparable trend bundle starts in 2018; although WHO's broader dashboard covers 2016–2024, 2016–2017 are not in these exports. For a new WHO release, download its official chart exports and update the parser's release metadata only after checking the new observation year and terms.

For other files, AMR Radar does not assume an undocumented WHO API. Download a file using the official dashboard's available export function, review the applicable reuse terms, then inspect it:

```powershell
python scripts/inspect_dataset.py --input data/raw/glass_amr.xlsx
python scripts/ingest_glass.py --input data/raw/glass_amr.xlsx --dataset-type amr --output data/processed/import-report.json
python scripts/validate_dataset.py --input data/raw/glass_amr.xlsx
python scripts/export_dataset.py --input data/processed/import-report.json --output data/processed/normalized.csv
```

For ambiguous exports, provide an explicit JSON field mapping to `ingest_glass.py` or `validate_dataset.py`. Review the report first; add `--commit` to `ingest_glass.py` only when you want the valid rows written to the configured database. The file checksum prevents exact-file reimports. The dedicated GLASS dashboard export parser is documented in [DATA_SOURCES.md](DATA_SOURCES.md).

## API overview

- `GET /api/v1/health`
- `GET /api/v1/overview`
- `GET /api/v1/metadata/filters`
- `GET /api/v1/observations` — filters, page, page size
- `GET /api/v1/countries` and `GET /api/v1/countries/{country_code}`
- `GET /api/v1/pathogens` and `GET /api/v1/pathogens/{pathogen_id}`
- `GET /api/v1/signals`
- `GET /api/v1/data-quality/summary` and `/report`
- `GET /api/v1/methodology`
- `GET /api/v1/export/observations`

The local CLI import workflow is used instead of a public unauthenticated upload endpoint. API docs are generated by FastAPI.

## Data and methods

The bundled WHO GLASS dashboard export was refreshed 30 November 2026 and contains unadjusted country-reported observations for 2018–2024. The latest observation year is 2024; a dashboard refresh date is not an observation year. This snapshot does not include 2025 or 2026 AMR results. WHO modelled estimates are a separate evidence product and are not combined with the reported rows.

Trend lines are arithmetic means of available reported percentages, not pooled estimates. Missing data are not zero-filled or interpolated. The default candidate signal requires four valid years and a latest sample count of at least 30, then checks a 15 percentage-point final step and a two-MAD-scaled deviation. These are AMR Radar defaults, not WHO methodology. See [METHODOLOGY.md](METHODOLOGY.md), [MODEL_CARD.md](MODEL_CARD.md), and [DATA_DICTIONARY.md](DATA_DICTIONARY.md).

## Tests

```powershell
cd frontend
npm test
npm run build
cd ..\backend
pytest
```

The backend tests include analytics and CSV/XLSX mapping/validation cases. The frontend tests cover interactive filters, missing-data behavior, and descriptive summaries. Add end-to-end browser coverage before a public release.

## Limitations and ethics

- The comparable trend export bundle covers 2018–2024. It does not include the 2016–2017 values available elsewhere in WHO's broader dashboard, or unpublished 2025–2026 AMR observations.
- Only combinations offered by the dashboard's selected-year filters are included; this is not every observation held by GLASS.
- Country comparisons depend on reporting coverage, definitions, and sample sizes.
- No WHO logo or endorsement is implied.
- Surveillance observations are affected by sampling, case mix, laboratory methods, and reporting continuity.
- Candidate signals do not prove outbreaks, mutation, transmission, causation, or clinical relevance.
- This project is not clinical decision support and must not recommend antibiotics or dosages.
- No patient-level or identifiable health data are intended or accepted.
- Data-source reuse terms must be checked before redistributing source exports.

## Contributing and license

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), and [ROADMAP.md](ROADMAP.md). The software is released under the MIT License; source-data rights and attribution remain governed by their respective terms.
