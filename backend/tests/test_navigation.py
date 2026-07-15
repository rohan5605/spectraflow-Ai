def test_list_pois(client):
    res = client.get("/api/v1/navigate/pois")
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)
    assert len(data) >= 10


def test_navigate_to_specific_gate_matches_correct_poi(client):
    res = client.post("/api/v1/navigate", json={
        "current_x": 50, "current_y": 50, "current_level": 1,
        "destination_query": "How do I get to Gate C?",
    })
    assert res.status_code == 200
    data = res.json()
    assert data["matched"] is True
    assert data["destination"]["id"] == "gate-c"
    assert data["distance_meters"] > 0
    assert data["eta_minutes"] >= 1


def test_navigate_nearest_restroom_picks_closest(client):
    res = client.post("/api/v1/navigate", json={
        "current_x": 90, "current_y": 50, "current_level": 1,
        "destination_query": "nearest restroom",
    })
    assert res.status_code == 200
    data = res.json()
    assert data["matched"] is True
    assert data["destination"]["category"] == "RESTROOM"
    assert data["destination"]["id"] == "restroom-east"  # closest to (90, 50)


def test_navigate_unmatched_query_returns_helpful_message(client):
    res = client.post("/api/v1/navigate", json={
        "current_x": 50, "current_y": 50, "current_level": 1,
        "destination_query": "zzz totally unmatched gibberish xyz123",
    })
    assert res.status_code == 200
    data = res.json()
    assert data["matched"] is False
    assert "message" in data
