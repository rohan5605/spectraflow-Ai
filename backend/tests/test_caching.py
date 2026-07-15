import pytest

from app.core.cache import BoundedCache


@pytest.fixture(autouse=True)
def _clear_service_caches():
    """Ensures each test starts with empty RAG/translation caches, so cache
    hits observed in one test can't be silently caused by a previous test."""
    from app.services import rag_service, translation_service
    rag_service._answer_cache = BoundedCache(max_size=256)
    translation_service._translation_cache = BoundedCache(max_size=256)
    yield


def test_bounded_cache_basic_get_set():
    cache = BoundedCache(max_size=3)
    assert cache.get("a") is None
    cache.set("a", "value-a")
    assert cache.get("a") == "value-a"


def test_bounded_cache_never_stores_none():
    cache = BoundedCache(max_size=3)
    cache.set("a", None)
    assert cache.get("a") is None
    assert len(cache) == 0


def test_bounded_cache_evicts_least_recently_used():
    cache = BoundedCache(max_size=2)
    cache.set("a", 1)
    cache.set("b", 2)
    cache.get("a")  # touch "a" so "b" becomes the least-recently-used
    cache.set("c", 3)  # should evict "b", not "a"
    assert cache.get("a") == 1
    assert cache.get("b") is None
    assert cache.get("c") == 3


def test_rag_answer_cache_avoids_duplicate_gemini_calls(monkeypatch):
    """Two identical questions should only trigger one Gemini call -- the
    second is served from the answer cache."""
    from app.services import gemini_service, rag_service

    call_count = {"n": 0}

    def fake_generate(prompt, system_instruction=None, temperature=0.4, max_output_tokens=512):
        call_count["n"] += 1
        return "A cached-friendly grounded answer."

    monkeypatch.setattr(gemini_service, "generate", fake_generate)

    query = "What happens during a stairwell bottleneck at Gate B?"
    first = rag_service.answer_query(query)
    second = rag_service.answer_query(query)

    assert first == second
    assert call_count["n"] == 1  # second call was served from cache, not Gemini


def test_translation_cache_avoids_duplicate_gemini_calls(monkeypatch):
    from app.services import gemini_service, translation_service

    call_count = {"n": 0}

    def fake_generate(prompt, system_instruction=None, temperature=0.4, max_output_tokens=512):
        call_count["n"] += 1
        return "Texte traduit"

    monkeypatch.setattr(gemini_service, "generate", fake_generate)

    text = "Where is the accessible elevator?"
    first, first_ai = translation_service.translate(text, "en", "fr")
    second, second_ai = translation_service.translate(text, "en", "fr")

    assert first == second == "Texte traduit"
    assert first_ai is True and second_ai is True
    assert call_count["n"] == 1
