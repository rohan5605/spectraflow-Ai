import io

# 1x1 transparent PNG, used as a minimal valid image fixture for the vision endpoint
_TINY_PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4"
    "890000000a49444154789c6360000002000155a2f6d90000000049454e44ae426082"
)


def test_vision_analyze_returns_risk_assessment(client):
    files = {"file": ("test_frame.png", io.BytesIO(_TINY_PNG), "image/png")}
    res = client.post("/api/v1/vision/analyze", files=files)
    assert res.status_code == 200
    data = res.json()
    assert data["risk_level"] in ("NORMAL", "ELEVATED", "CRITICAL")
    assert "ai_summary" in data and len(data["ai_summary"]) > 0


def test_vision_history_records_analysis(client):
    files = {"file": ("history_test.png", io.BytesIO(_TINY_PNG), "image/png")}
    client.post("/api/v1/vision/analyze", files=files)
    res = client.get("/api/v1/vision/history")
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)
    assert len(data) >= 1


def test_accessibility_request_lifecycle(client):
    create_res = client.post("/api/v1/accessibility/requests", json={
        "request_type": "WHEELCHAIR",
        "location_details": "Gate C Plaza",
        "fan_name": "Test Fan",
    })
    assert create_res.status_code == 200
    data = create_res.json()
    assert data["status"] == "ACKNOWLEDGED"
    assert data["eta_minutes"] <= 3

    list_res = client.get("/api/v1/accessibility/requests")
    assert list_res.status_code == 200
    assert any(r["id"] == data["id"] for r in list_res.json())


def test_sustainability_bins_flags_high_fill(client):
    res = client.get("/api/v1/sustainability/bins")
    assert res.status_code == 200
    data = res.json()
    assert "bins" in data
    assert "priority_dispatch" in data
    # Seed data includes BIN-B3 at 87% fill, which must be flagged
    flagged_ids = [b["bin_id"] for b in data["priority_dispatch"]]
    assert "BIN-B3" in flagged_ids


def test_crowd_prediction_endpoint(client):
    res = client.get("/api/v1/crowd/predict?horizon_minutes=30")
    assert res.status_code == 200
    data = res.json()
    assert data["horizon_minutes"] == 30
    assert len(data["forecasts"]) == 4
    for forecast in data["forecasts"]:
        assert forecast["risk_level"] in ("NORMAL", "ELEVATED", "CRITICAL")


def test_crowd_risk_threshold_matches_shared_constant():
    """
    Regression test for a real bug: predict_crowd() used to hardcode 0.45 as
    its ELEVATED cutoff while the frontend legend/gate coloring used 0.4,
    silently disagreeing on where "elevated" starts. Both now import the
    same app.core.constants values, so this asserts the backend's actual
    boundary behavior matches the documented constant exactly.
    """
    from app.agents.orchestrator import predict_crowd
    from app.core.constants import CROWD_DENSITY_CRITICAL_THRESHOLD, CROWD_DENSITY_WARNING_THRESHOLD

    just_below_warning = [{
        "gate_name": "Test Gate", "crowd_density_score": CROWD_DENSITY_WARNING_THRESHOLD - 0.01, "trend_per_5min": 0.0,
    }]
    at_warning = [{
        "gate_name": "Test Gate", "crowd_density_score": CROWD_DENSITY_WARNING_THRESHOLD, "trend_per_5min": 0.0,
    }]
    at_critical = [{
        "gate_name": "Test Gate", "crowd_density_score": CROWD_DENSITY_CRITICAL_THRESHOLD, "trend_per_5min": 0.0,
    }]

    assert predict_crowd(just_below_warning, horizon_minutes=0)[0]["risk_level"] == "NORMAL"
    assert predict_crowd(at_warning, horizon_minutes=0)[0]["risk_level"] == "ELEVATED"
    assert predict_crowd(at_critical, horizon_minutes=0)[0]["risk_level"] == "CRITICAL"


def test_transit_optimize_endpoint(client):
    res = client.get("/api/v1/transit/optimize")
    assert res.status_code == 200
    data = res.json()
    assert len(data["recommendations"]) == 4
    for rec in data["recommendations"]:
        assert rec["recommended_shuttles"] >= 1


def test_gate_telemetry_endpoint(client):
    res = client.get("/api/v1/gates/telemetry")
    assert res.status_code == 200
    assert len(res.json()) == 4
