import pytest

from app.core.config import settings


@pytest.fixture()
def with_admin_api_key():
    """Temporarily enables write-protection for a single test, then restores
    open demo mode so other tests (which assume no auth) aren't affected."""
    settings.ADMIN_API_KEY = "test-secret-key-123"
    yield "test-secret-key-123"
    settings.ADMIN_API_KEY = ""


def test_writes_are_open_by_default(client):
    """With ADMIN_API_KEY unset (the default), no header is required."""
    res = client.post("/api/v1/incidents", json={
        "title": "Open mode test", "description": "desc", "category": "CROWD",
        "latitude": 1.0, "longitude": 2.0, "location_details": "loc",
    })
    assert res.status_code == 200


def test_write_rejected_without_api_key(client, with_admin_api_key):
    res = client.post("/api/v1/incidents", json={
        "title": "Should be blocked", "description": "desc", "category": "CROWD",
        "latitude": 1.0, "longitude": 2.0, "location_details": "loc",
    })
    assert res.status_code == 401


def test_write_rejected_with_wrong_api_key(client, with_admin_api_key):
    res = client.post(
        "/api/v1/incidents",
        json={"title": "Should be blocked", "description": "desc", "category": "CROWD",
              "latitude": 1.0, "longitude": 2.0, "location_details": "loc"},
        headers={"X-API-Key": "wrong-key"},
    )
    assert res.status_code == 401


def test_write_succeeds_with_correct_api_key(client, with_admin_api_key):
    res = client.post(
        "/api/v1/incidents",
        json={"title": "Should succeed", "description": "desc", "category": "CROWD",
              "latitude": 1.0, "longitude": 2.0, "location_details": "loc"},
        headers={"X-API-Key": with_admin_api_key},
    )
    assert res.status_code == 200


def test_reads_never_require_api_key(client, with_admin_api_key):
    """GET endpoints stay public even when write-protection is enabled."""
    res = client.get("/api/v1/incidents")
    assert res.status_code == 200


def test_gzip_compression_available(client):
    res = client.get("/api/v1/navigate/pois", headers={"Accept-Encoding": "gzip"})
    assert res.status_code == 200
    # httpx's TestClient auto-decompresses, so just confirm the endpoint
    # still returns valid data with compression negotiation in play.
    assert len(res.json()) >= 10
