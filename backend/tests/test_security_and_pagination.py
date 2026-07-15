import io


def test_security_headers_present(client):
    res = client.get("/")
    assert res.headers.get("x-content-type-options") == "nosniff"
    assert res.headers.get("x-frame-options") == "DENY"
    assert "referrer-policy" in res.headers
    assert "permissions-policy" in res.headers


def test_vision_rejects_oversized_file(client):
    big_file = b"x" * (9 * 1024 * 1024)  # 9 MB > 8 MB cap
    files = {"file": ("big.png", io.BytesIO(big_file), "image/png")}
    res = client.post("/api/v1/vision/analyze", files=files)
    assert res.status_code == 413


def test_vision_rejects_disallowed_content_type(client):
    files = {"file": ("malware.exe", io.BytesIO(b"MZ..."), "application/x-msdownload")}
    res = client.post("/api/v1/vision/analyze", files=files)
    assert res.status_code == 415


def test_vision_rejects_empty_file(client):
    files = {"file": ("empty.png", io.BytesIO(b""), "image/png")}
    res = client.post("/api/v1/vision/analyze", files=files)
    assert res.status_code == 400


def test_vision_sanitizes_path_in_filename(client):
    tiny_png = bytes.fromhex(
        "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4"
        "890000000a49444154789c6360000002000155a2f6d90000000049454e44ae426082"
    )
    files = {"file": ("../../etc/passwd.png", io.BytesIO(tiny_png), "image/png")}
    res = client.post("/api/v1/vision/analyze", files=files)
    assert res.status_code == 200
    # basename() must strip the path traversal components
    assert "/" not in res.json()["filename"]
    assert ".." not in res.json()["filename"]


def test_incidents_pagination_limit(client):
    for i in range(5):
        client.post("/api/v1/incidents", json={
            "title": f"Pagination test {i}",
            "description": "desc",
            "category": "CROWD",
            "latitude": 1.0, "longitude": 2.0,
            "location_details": "loc",
        })
    res = client.get("/api/v1/incidents?limit=2")
    assert res.status_code == 200
    assert len(res.json()) == 2


def test_incidents_status_filter(client):
    client.post("/api/v1/incidents", json={
        "title": "Filter test incident",
        "description": "desc",
        "category": "SECURITY",
        "latitude": 1.0, "longitude": 2.0,
        "location_details": "loc",
    })
    res = client.get("/api/v1/incidents?status=OPEN&limit=500")
    assert res.status_code == 200
    assert all(inc["status"] == "OPEN" for inc in res.json())


def test_accessibility_requests_pagination(client):
    for i in range(3):
        client.post("/api/v1/accessibility/requests", json={
            "request_type": "WHEELCHAIR",
            "location_details": f"Test location {i}",
        })
    res = client.get("/api/v1/accessibility/requests?limit=1")
    assert res.status_code == 200
    assert len(res.json()) == 1
