def test_rag_query_returns_grounded_answer(client):
    res = client.post("/api/v1/query-rag", json={"query": "What should I do if I detect a crowd bottleneck at an exit?"})
    assert res.status_code == 200
    data = res.json()
    assert data["document_category"] == "egress"
    assert "ai_answer" in data and len(data["ai_answer"]) > 0


def test_rag_query_medical_category(client):
    res = client.post("/api/v1/query-rag", json={"query": "A fan is showing signs of heatstroke, what's the protocol?"})
    assert res.status_code == 200
    assert res.json()["document_category"] == "medical"


def test_rag_query_no_match_falls_back_to_general(client):
    res = client.post("/api/v1/query-rag", json={"query": "asdkjaskjd totally unrelated gibberish query"})
    assert res.status_code == 200
    assert res.json()["document_category"] == "general"


def test_translate_endpoint(client):
    res = client.post("/api/v1/translate-voice", json={
        "text": "Please help me, I cannot find my seat.",
        "source_lang": "en",
        "target_lang": "es",
    })
    assert res.status_code == 200
    data = res.json()
    assert data["translated_text"] != ""
    assert data["target_lang"] == "es"


def test_assistant_chat_endpoint(client):
    res = client.post("/api/v1/assistant/chat", json={
        "message": "Where is the nearest shuttle?",
        "target_lang": "en",
    })
    assert res.status_code == 200
    data = res.json()
    assert "reply" in data and len(data["reply"]) > 0
