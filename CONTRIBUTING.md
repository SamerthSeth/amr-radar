# Contributing

Contributions are welcome. Keep changes small enough to review and explain analytical decisions in plain language.

## Development

1. Install Node.js 22+ and Python 3.12+; Docker is optional for PostgreSQL.
2. Install the frontend with `cd frontend && npm install`.
3. Install the backend with `python -m venv .venv`, activate it, then `pip install -r backend/requirements.txt`.
4. Start PostgreSQL with `docker compose up -d db`, or use the backend's local SQLite default.
5. Start the API from `backend/` with `uvicorn app.main:app --reload` and the UI from `frontend/` with `npm run dev`.
6. Run `npm test && npm run build` in `frontend/`; run `pytest` from `backend/`.

## Data and methods

- Do not commit raw source files unless reuse terms explicitly allow it.
- Never present synthetic values as WHO surveillance data.
- Preserve source values and provenance; make normalization and derivation explicit.
- Keep missing data null and do not infer sample counts from percentages.
- Candidate signals require reproducible rules and clear uncertainty. Do not add generic ML without evidence that the available data support it.
- Update the methodology and data dictionary when behavior or fields change.

## Pull requests

Describe user-visible changes, the evidence/source basis for data changes, checks actually run, and known limitations. Avoid claims of real-world validity based only on synthetic fixtures.
