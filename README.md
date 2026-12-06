# AMR Radar

**Open-source global antimicrobial resistance surveillance intelligence.** AMR Radar is designed to help researchers and public-health analysts explore reported AMR observations, surveillance coverage, and data-quality limitations in one transparent workspace.

> **SYNTHETIC DEMO DATA — NOT OFFICIAL WHO SURVEILLANCE DATA.** The bundled fixture is fictional and exists to exercise the application. It must not be cited as real-world evidence.

## Why this project

Antimicrobial resistance (AMR) is the ability of microorganisms to survive or grow despite exposure to medicines designed to inhibit or kill them. Public surveillance data can help show which pathogen–antibiotic observations are reported and where coverage is missing. A change in a reported percentage does not automatically mean an emerging threat: sample counts, reporting continuity, testing methods, and comparability matter.

AMR Radar adds an explicit analytical layer to surveillance data. It distinguishes reported observations from modelled estimates, keeps missing values missing, exposes data-quality components, and labels unusual patterns as **candidate signals** that require expert review.

## MVP features

- Overview cards computed from the active dataset and an interactive coverage map. Demo marker locations are explicitly illustrative because country identifiers are fictional.
- Global explorer with country, pathogen, antibiotic, infection-type, year-range, and minimum-sample filters; trend summaries, country comparison, pathogen–antibiotic matrix, record table, and filtered CSV export.
- Pathogen explorer, searchable country profiles, and up-to-five country coverage comparison.
- Candidate signal monitor with eligibility, threshold, historical baseline, sample count, algorithm version, and suggested follow-up.
- Surveillance quality page with country/year availability matrix, missingness counts, duplicates, and a component-based AMR Radar score.
- Methodology/about pages with source references, limitations, and responsible-use notes.
- CSV/XLSX profiling, suggested schema mappings, validation reports, and CLI import/export tools.
- FastAPI REST API, SQLAlchemy 2 models, Alembic migration, SQLite local default, PostgreSQL Compose setup, and frontend/backend CI workflows.

The UI starts from the bundled synthetic fixture if the API is unavailable. In that mode, every page and export keeps a persistent synthetic-data label. When connected, it reads the active dataset and import metadata from the FastAPI API. If signal retrieval fails, the frontend calculates fallback signals from the currently loaded active dataset rather than mixing in the bundled fixture.

## Screenshots

The frontend has been smoke-tested in a browser against the bundled fixture, including filtering, country profiles, signal evidence, and the CSV action. Screenshot images are not packaged yet. The current workspace environment does not include a usable Python runtime or Docker, so the backend could not be started for an integrated screenshot.

## Architecture

```mermaid
flowchart LR
  Browser[React + TypeScript + Vite] -->|REST / JSON| API[FastAPI]
  Browser -->|API unavailable| Demo[Bundled synthetic fixture]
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

### Run from GitHub

[Launch AMR Radar in GitHub Codespaces](https://codespaces.new/SamerthSeth/amr-radar?quickstart=1), or open the repository and choose **Code → Codespaces → Create codespace on main**. The Codespaces setup installs the frontend and starts the demo; GitHub opens the preview on port 5173. It uses the clearly labelled fictional sample data and does not need the API.

### Run on Windows

Install Node.js 22 or newer, then double-click `run-demo.bat`. A terminal opens the preview URL; keep that window open while using the site.

### Frontend-only preview

Requires Node.js 22 or newer. This runs the interface against the clearly labelled bundled fixture.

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

The API creates its local SQLite tables and seeds the demo fixture on first start. Browse `http://localhost:8000/docs` for OpenAPI docs and `http://localhost:8000/api/v1/health` for health status. Start the frontend in another terminal with `npm run dev`; it will prefer the API and fall back to the same bundled fixture if the API is unreachable.

### Docker Compose with PostgreSQL

Requires Docker Desktop / Docker Engine and Compose.

```powershell
docker compose up --build
```

Open `http://localhost:8080`; the API is exposed at `http://localhost:8000`. For any shared deployment, set a unique `POSTGRES_PASSWORD` and review CORS, secrets, backups, and TLS configuration first.

## Environment

Copy `.env.example` to `.env` for local configuration. `DATABASE_URL` defaults to SQLite in the API if unset. `VITE_API_BASE_URL` defaults to `http://localhost:8000`. Raw downloaded files under `data/raw/` and processed reports under `data/processed/` are ignored by Git.

## Data import workflow

AMR Radar does not assume an undocumented WHO API and does not scrape private dashboard endpoints. Download a file using the official dashboard's available export function, review the applicable reuse terms, then inspect it:

```powershell
python scripts/inspect_dataset.py --input data/raw/glass_amr.xlsx
python scripts/ingest_glass.py --input data/raw/glass_amr.xlsx --dataset-type amr --output data/processed/import-report.json
python scripts/validate_dataset.py --input data/raw/glass_amr.xlsx
python scripts/export_dataset.py --input data/processed/import-report.json --output data/processed/normalized.csv
```

For ambiguous exports, provide an explicit JSON field mapping to `ingest_glass.py` or `validate_dataset.py`. Review the report first; add `--commit` to `ingest_glass.py` only when you want the valid rows written to the configured database. The file checksum prevents exact-file reimports. The importer has not been tested against an actual WHO export because no source file was supplied. See [DATA_SOURCES.md](DATA_SOURCES.md) for source context and limits.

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

The supplied project brief describes a WHO GLASS release updated 30 November 2026 covering 2016–2024. That context is documented in [DATA_SOURCES.md](DATA_SOURCES.md) as user-provided and is not represented as repository data. The WHO AMR dashboard provides unadjusted reported data; modelled estimates are separately published and are not combined here.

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

- The current dataset is synthetic; the application does not include real WHO observations.
- Synthetic country locations and identifiers are illustrative only.
- No WHO logo or endorsement is implied.
- Surveillance observations are affected by sampling, case mix, laboratory methods, and reporting continuity.
- Candidate signals do not prove outbreaks, mutation, transmission, causation, or clinical relevance.
- This project is not clinical decision support and must not recommend antibiotics or dosages.
- No patient-level or identifiable health data are intended or accepted.
- Data-source reuse terms must be checked before redistributing source exports.

## Contributing and license

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), and [ROADMAP.md](ROADMAP.md). The software is released under the MIT License; source-data rights and attribution remain governed by their respective terms.
