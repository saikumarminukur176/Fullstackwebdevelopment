from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_index_ui():
    response = client.get("/")
    assert response.status_code == 200
    assert "PDS Incident Dashboard" in response.text


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "pds-incident-api"


def test_ready():
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_metrics_endpoint():
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "http_requests_total" in response.text


def test_list_incidents():
    response = client.get("/api/v1/incidents")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1


def test_create_and_get_incident():
    payload = {
        "title": "Synthetic smoke test alert",
        "severity": "high",
        "description": "Created by pytest.",
    }
    create_resp = client.post("/api/v1/incidents", json=payload)
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["title"] == payload["title"]
    assert created["severity"] == "high"
    assert created["status"] == "open"

    get_resp = client.get(f"/api/v1/incidents/{created['id']}")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == created["id"]


def test_get_incident_not_found():
    response = client.get("/api/v1/incidents/999999")
    assert response.status_code == 404


def test_create_incident_invalid_severity():
    payload = {"title": "Bad severity", "severity": "urgent", "description": ""}
    response = client.post("/api/v1/incidents", json=payload)
    assert response.status_code == 422
