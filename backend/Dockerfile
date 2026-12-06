FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY backend/migrations ./migrations
COPY backend/alembic.ini ./alembic.ini
COPY frontend/public/glass_amr_2018_2024.json /data/glass_amr_2018_2024.json
ENV SEED_DATA_PATH=/data/glass_amr_2018_2024.json \
    SEED_DATA_KIND=official \
    SEED_DATASET_VERSION="Dashboard refresh 2026-11-30; comparable trend exports 2018-2024" \
    SEED_DATA_RETRIEVED_AT=2026-12-06 \
    SEED_ORIGINAL_FILENAME="WHO GLASS dashboard exports (103 files)"
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
