"""
Thin wrapper around Gemini so the rest of the app never talks to the SDK
directly. Uses the unified `google-genai` SDK, which supports TWO auth modes
through the same interface:

  1. API KEY MODE (GEMINI_API_KEY env var) - the Gemini Developer API.
     Host-agnostic: works on Render, Railway, Fly.io, a laptop, anywhere.
     Get a free key at https://aistudio.google.com/apikey
  2. VERTEX AI MODE (GCP_PROJECT_ID env var) - uses Application Default
     Credentials, which Cloud Run provides automatically via its service
     account. GCP-native, no key management needed on Cloud Run.

If neither is configured, every function returns None and callers fall back
to deterministic rule-based logic, so the app ALWAYS runs end-to-end even
without any cloud access -- judges/graders can run it with zero setup.
"""
import logging

from app.core.config import settings

logger = logging.getLogger("spectraflow.gemini")

_client = None
_init_attempted = False
_ai_ready = False
_mode = "SIMULATION"


def _init_client():
    global _client, _init_attempted, _ai_ready, _mode
    if _init_attempted:
        return
    _init_attempted = True
    try:
        from google import genai

        if settings.GEMINI_API_KEY:
            _client = genai.Client(api_key=settings.GEMINI_API_KEY)
            _mode = "API_KEY"
        elif settings.GCP_PROJECT_ID:
            _client = genai.Client(
                vertexai=True, project=settings.GCP_PROJECT_ID, location=settings.GCP_LOCATION
            )
            _mode = "VERTEX_AI"
        else:
            raise RuntimeError("Neither GEMINI_API_KEY nor GCP_PROJECT_ID is configured")

        _ai_ready = True
        logger.info("Gemini client initialized in %s mode (model=%s).", _mode, settings.GEMINI_MODEL)
    except Exception as e:  # noqa: BLE001 - intentional fallback boundary
        _client = None
        _ai_ready = False
        logger.warning("Gemini unavailable -> running in SIMULATION MODE. Reason: %s", e)


def is_ai_enabled() -> bool:
    _init_client()
    return _ai_ready


def get_mode() -> str:
    _init_client()
    return _mode if _ai_ready else "SIMULATION"


def generate(prompt: str, system_instruction: str = None, temperature: float = 0.4,
             max_output_tokens: int = 512) -> str | None:
    """Returns generated text, or None if AI is unavailable (caller must fall back)."""
    _init_client()
    if not _ai_ready:
        return None
    try:
        from google.genai import types
        response = _client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=temperature,
                max_output_tokens=max_output_tokens,
            ),
        )
        return (response.text or "").strip() or None
    except Exception as e:  # noqa: BLE001
        logger.error("Gemini generation failed: %s", e)
        return None


def analyze_image_bytes(image_bytes: bytes, mime_type: str, prompt: str) -> str | None:
    """Multimodal helper for CCTV frame analysis (Gemini Vision)."""
    _init_client()
    if not _ai_ready:
        return None
    try:
        from google.genai import types
        image_part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)
        response = _client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=[image_part, prompt],
        )
        return (response.text or "").strip() or None
    except Exception as e:  # noqa: BLE001
        logger.error("Gemini vision analysis failed: %s", e)
        return None


def embed_texts(texts: list) -> list | None:
    """Returns a list of embedding vectors (list[list[float]]), or None if unavailable."""
    _init_client()
    if not _ai_ready:
        return None
    try:
        response = _client.models.embed_content(model=settings.EMBEDDING_MODEL, contents=texts)
        return [e.values for e in response.embeddings]
    except Exception as e:  # noqa: BLE001
        logger.error("Gemini embedding failed: %s", e)
        return None
