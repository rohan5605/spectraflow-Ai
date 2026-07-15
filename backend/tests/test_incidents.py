def test_list_incidents_seeded(client):
    res = client.get("/api/v1/incidents")
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)
    assert len(data) >= 2  # seed data from db.py._seed_if_empty


def test_create_incident_returns_ai_analysis(client):
    payload = {
        "title": "Test smoke detected near kiosk",
        "description": "Volunteer reports light smoke near concession kiosk 5.",
        "category": "SECURITY",
        "latitude": 49.28,
        "longitude": -123.11,
        "location_details": "Kiosk 5, Concourse East",
        "detected_by": "VOLUNTEER",
    }
    res = client.post("/api/v1/incidents", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["title"] == payload["title"]
    assert data["status"] == "OPEN"
    assert data["category"] == "SECURITY"
    assert "ai_summary" in data and len(data["ai_summary"]) > 0
    assert isinstance(data["suggested_actions"], list)
    assert len(data["suggested_actions"]) >= 1
    assert "id" in data


def test_incident_status_update(client):
    create_res = client.post("/api/v1/incidents", json={
        "title": "Update test incident",
        "description": "Testing status update flow.",
        "category": "CROWD",
        "latitude": 1.0, "longitude": 2.0,
        "location_details": "Test Location",
    })
    incident_id = create_res.json()["id"]

    update_res = client.put(f"/api/v1/incidents/{incident_id}", json={"status": "RESOLVED"})
    assert update_res.status_code == 200
    assert update_res.json()["status"] == "RESOLVED"


def test_incident_dispatch(client):
    create_res = client.post("/api/v1/incidents", json={
        "title": "Dispatch test incident",
        "description": "Testing dispatch flow.",
        "category": "MEDICAL",
        "latitude": 1.0, "longitude": 2.0,
        "location_details": "Test Location",
    })
    incident_id = create_res.json()["id"]

    dispatch_res = client.post(f"/api/v1/incidents/{incident_id}/dispatch", json={"action": "Send medical team"})
    assert dispatch_res.status_code == 200
    data = dispatch_res.json()
    assert data["status"] == "DISPATCHED"
    assert data["incident_id"] == incident_id


def test_dispatch_nonexistent_incident_returns_404(client):
    res = client.post("/api/v1/incidents/does-not-exist/dispatch", json={"action": "test"})
    assert res.status_code == 404


def test_update_nonexistent_incident_returns_404(client):
    res = client.put("/api/v1/incidents/does-not-exist", json={"status": "OPEN"})
    assert res.status_code == 404
