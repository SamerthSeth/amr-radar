# AMR Radar implementation plan

## Product rules

- Treat WHO reported surveillance measurements as unadjusted observations; never blend them with modelled estimates.
- Keep missing measurements null, never zero-fill or interpolate them.
- Label the bundled fixture as synthetic on every page and in every data export.
- Call analytical outputs candidate signals; they are prompts for review, not outbreak or clinical conclusions.
- Keep source provenance and original values alongside normalized fields.

## Delivery sequence

1. **Foundation** — React, TypeScript, Vite, FastAPI, SQLAlchemy models, PostgreSQL Compose configuration, shared API contracts, and initial documentation.
2. **Data engineering** — deterministic synthetic fixture, CSV/XLSX inspection, explicit column mapping, validation report, provenance, and CLI import/export workflows.
3. **Dashboard** — overview, coverage map, explorer, pathogen and country views, quality page, signal monitor, and methodology/about pages.
4. **Intelligence** — reproducible eligibility checks, Wilson intervals for count data, year-to-year changes, robust candidate signal rules, and component quality scoring.
5. **Polish** — responsive scientific UI, data export, empty/error states, accessibility, and documentation.
6. **Release readiness** — tests, Dockerfiles, Compose, CI, and setup instructions. Environment-dependent checks are reported honestly.

## Current implementation status

- [x] Inspected the empty workspace and selected a modular monorepo.
- [x] Created the React/Vite frontend, FastAPI API source, SQLAlchemy schema, initial Alembic migration, and Compose configuration.
- [x] Implemented synthetic fixture generation, CSV/XLSX inspection, explicit mappings, validation reporting, CLI import/export, and active-dataset isolation.
- [x] Implemented the overview, explorer, pathogen and country views, quality report, candidate-signal monitor, methodology, and about pages.
- [x] Ran frontend unit tests (8 passed), production build, dependency audit (0 vulnerabilities), and browser smoke checks for overview, filters, country profile, signal evidence, and CSV action.
- [ ] Execute backend tests, API startup, migrations, CLI import, and PostgreSQL Compose. Python and Docker are unavailable in this environment; the attempted temporary Python runtime setup was rejected by the command runner's policy.
- [ ] Add packaged screenshots and end-to-end automation after the backend stack can run.

## Decisions and constraints

- The workspace initially contained only `work/` and `outputs/`; no prior application files were present.
- Node.js 26/npm 11 are available. The `python` commands resolve only to Windows Store stubs, and Docker is absent. Python and Compose source can be authored but cannot be executed here.
- The demo uses fictional country codes and generated aggregate observations. It is not WHO data and does not estimate real-world resistance.
- SQLite is the default local database for a no-setup API run; Compose uses PostgreSQL. The SQLAlchemy schema and migration support both.
