def test_root_health(client):
    res = client.get("/")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "SpectraFlow AI Operational"
    assert data["ai_mode"] in ("SIMULATION", "API_KEY", "VERTEX_AI")


def test_healthz(client):
    res = client.get("/healthz")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_ai_status_endpoint(client):
    res = client.get("/api/v1/system/ai-status")
    assert res.status_code == 200
    data = res.json()
    assert "ai_enabled" in data
    assert "mode" in data
