"""
Multilingual translation + fan assistant chat, backed by Gemini.
Falls back to a small canned phrasebook so demos never break offline.
"""
from app.core.cache import BoundedCache
from app.services import gemini_service

_translation_cache = BoundedCache(max_size=256)

_LANG_NAMES = {
    "en": "English", "es": "Spanish", "pt": "Portuguese", "fr": "French",
    "de": "German", "ar": "Arabic", "ja": "Japanese", "ko": "Korean",
    "zh": "Chinese", "hi": "Hindi",
}

_PHRASEBOOK = {
    "how do i get to the transit center?": {
        "es": "¿Cómo llego al centro de tránsito?",
        "pt": "Como faço para chegar ao centro de transporte?",
        "fr": "Comment puis-je me rendre au centre de transit?",
        "de": "Wie komme ich zum Transitzentrum?",
    },
    "please help me, i cannot find my seat.": {
        "es": "Por favor ayúdeme, no encuentro mi asiento.",
        "pt": "Por favor me ajude, não consigo encontrar meu assento.",
        "fr": "S'il vous plaît, aidez-moi, je ne trouve pas mon siège.",
        "de": "Bitte helfen Sie mir, ich kann meinen Sitzplatz nicht finden.",
    },
}


def translate(text: str, source_lang: str, target_lang: str):
    normalized = text.lower().strip()
    if normalized in _PHRASEBOOK and target_lang in _PHRASEBOOK[normalized]:
        return _PHRASEBOOK[normalized][target_lang], False

    cache_key = f"{normalized}|{target_lang}"
    cached = _translation_cache.get(cache_key)
    if cached is not None:
        return cached, True

    target_name = _LANG_NAMES.get(target_lang, target_lang)
    system = (
        "You are a professional simultaneous interpreter for stadium volunteers. Translate the given text "
        f"into {target_name}. Preserve tone and urgency. Return ONLY the translated text, nothing else."
    )
    ai_text = gemini_service.generate(text, system_instruction=system, temperature=0.2, max_output_tokens=200)
    if ai_text:
        _translation_cache.set(cache_key, ai_text)
        return ai_text, True
    return f"[Translated to {target_lang.upper()}]: {text}", False


def assistant_reply(message: str, target_lang: str, sop_context: str = ""):
    target_name = _LANG_NAMES.get(target_lang, target_lang)
    system = (
        "You are the SpectraFlow AI Volunteer Hub assistant at a FIFA World Cup 2026 stadium. Be warm, brief "
        "(max 3 sentences), and practical. If SOP context is provided, ground your answer in it. "
        f"Always reply in {target_name}, regardless of the question's language."
    )
    prompt = f"SOP context: {sop_context}\n\nFan message: {message}" if sop_context else f"Fan message: {message}"
    ai_text = gemini_service.generate(prompt, system_instruction=system, temperature=0.5, max_output_tokens=200)
    if ai_text:
        return ai_text, True
    return (f"[Simulated reply, {target_name}] Thanks for your message — a volunteer will assist you "
            f"shortly regarding: '{message}'."), False
