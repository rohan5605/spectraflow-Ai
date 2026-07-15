"""
Retrieval-Augmented Generation over the Stadium Operations SOP corpus.

LIVE MODE:  embeds the corpus + query with Gemini text embeddings (via
            gemini_service, which works in both API-key and Vertex AI modes)
            and does cosine-similarity retrieval (stand-in for Vertex AI
            Vector Search at scale), then asks Gemini to answer using ONLY
            the retrieved excerpt (grounded generation).
FALLBACK:   keyword routing over the same corpus, identical UX/contract.
"""
import logging

from app.core.cache import BoundedCache
from app.data.store import STADIUM_SOP_CORPUS
from app.services import gemini_service

logger = logging.getLogger("spectraflow.rag")

_doc_embeddings = None
_doc_keys = list(STADIUM_SOP_CORPUS.keys())
_embeddings_attempted = False
_answer_cache = BoundedCache(max_size=256)

_KEYWORD_MAP = {
    "egress": ["crowd", "egress", "exit", "bottleneck", "stair"],
    "medical": ["medical", "heat", "hurt", "doctor", "injur", "faint", "sick"],
    "security": ["security", "fight", "suspect", "weapon", "threat", "aggressive"],
    "transit": ["transit", "bus", "shuttle", "train", "parking", "uber", "taxi"],
    "sustainability": ["waste", "trash", "recycle", "bin", "eco", "sustainab"],
    "accessibility": ["wheelchair", "accessib", "disab", "sign language", "sensory", "interpreter"],
}


def _init_embeddings():
    global _doc_embeddings, _embeddings_attempted
    if _embeddings_attempted:
        return
    _embeddings_attempted = True
    try:
        import numpy as np
        texts = list(STADIUM_SOP_CORPUS.values())
        vectors = gemini_service.embed_texts(texts)
        if not vectors:
            raise RuntimeError("Gemini embeddings unavailable")
        _doc_embeddings = np.array(vectors)
        logger.info("Embedding index built for %d SOP documents.", len(texts))
    except Exception as e:  # noqa: BLE001
        _doc_embeddings = None
        logger.warning("Embedding-based RAG unavailable -> keyword fallback. Reason: %s", e)


def _keyword_fallback(query: str):
    q = query.lower()
    for key, kws in _KEYWORD_MAP.items():
        if any(kw in q for kw in kws):
            return key, STADIUM_SOP_CORPUS[key]
    return "general", "No direct SOP match found. Please rephrase referencing egress, medical, security, transit, sustainability, or accessibility."


def retrieve(query: str):
    _init_embeddings()
    if _doc_embeddings is not None:
        try:
            import numpy as np
            vectors = gemini_service.embed_texts([query])
            if vectors:
                q_emb = np.array(vectors[0])
                norms = np.linalg.norm(_doc_embeddings, axis=1) * np.linalg.norm(q_emb) + 1e-8
                sims = (_doc_embeddings @ q_emb) / norms
                best_idx = int(sims.argmax())
                return _doc_keys[best_idx], STADIUM_SOP_CORPUS[_doc_keys[best_idx]]
        except Exception as e:  # noqa: BLE001
            logger.error("Embedding retrieval failed, using keyword fallback. %s", e)
    return _keyword_fallback(query)


def answer_query(query: str):
    cache_key = query.strip().lower()
    cached = _answer_cache.get(cache_key)
    if cached is not None:
        return cached

    category, matched = retrieve(query)
    system = (
        "You are SpectraFlow AI's stadium operations assistant for the FIFA World Cup 2026. "
        "Answer ONLY using the provided official SOP excerpt below. Be concise (2-4 sentences), "
        "actionable, and end with '(Source: operational_guide_v4.pdf)'. If the excerpt does not "
        "answer the question, say so honestly instead of guessing."
    )
    prompt = f"Official SOP excerpt [{category}]:\n{matched}\n\nQuestion: {query}\n\nAnswer:"
    ai_answer = gemini_service.generate(prompt, system_instruction=system, temperature=0.2, max_output_tokens=256)
    grounded = bool(ai_answer)
    if not ai_answer:
        ai_answer = f"Based on official FIFA Stadium Operations SOPs: {matched} (Source: operational_guide_v4.pdf)"

    result = (category, matched, ai_answer, grounded)
    if grounded:
        # Only cache genuinely AI-grounded answers -- never cache the
        # deterministic fallback, since that path exists precisely to stay
        # live/responsive to whether the AI backend is currently reachable.
        _answer_cache.set(cache_key, result)
    return result
