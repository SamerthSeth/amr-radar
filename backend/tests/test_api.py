from fastapi.testclient import TestClient

from app.main import app


def test_health_dashboard_filters_and_export():
    with TestClient(app) as client:
        health = client.get("/api/v1/health")
        assert health.status_code == 200
        assert health.json()["data_mode"] == "synthetic_demo"

        overview = client.get("/api/v1/overview").json()
        assert overview["country_count"] == 4
        assert overview["observation_count"] > 800

        response = client.get("/api/v1/observations", params={"country_code": "ARD", "pathogen": "Escherichia coli (E. coli)", "page_size": 20})
        assert response.status_code == 200
        assert response.json()["total"] > 0
        assert all(item["country_code"] == "ARD" for item in response.json()["items"])
        assert response.json()["data_period_start"] == 2016
        assert response.json()["data_period_end"] == 2024
        assert "fictional aggregate" in response.json()["license_attribution"]

        exported = client.get("/api/v1/export/observations", params={"country_code": "ARD"})
        assert exported.status_code == 200
        assert "SYNTHETIC DEMO DATA" in exported.text


def test_invalid_year_range_is_rejected():
    with TestClient(app) as client:
        response = client.get("/api/v1/observations", params={"year_from": 2024, "year_to": 2016})
        assert response.status_code == 422


def test_country_profile_and_quality_summary():
    with TestClient(app) as client:
        profile = client.get("/api/v1/countries/ARD")
        assert profile.status_code == 200
        assert profile.json()["country"]["name"] == "Ardinia"
        quality = client.get("/api/v1/data-quality/summary")
        assert quality.status_code == 200
        assert quality.json()["quality_score"] >= 0


def test_unknown_country_returns_404():
    with TestClient(app) as client:
        assert client.get("/api/v1/countries/ZZZ").status_code == 404
