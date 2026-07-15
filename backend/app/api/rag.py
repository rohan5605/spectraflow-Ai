from fastapi import APIRouter

from app.models.schemas import ChatRequest, RagQuery, TranslationRequest
from app.services import gemini_service, rag_service, translation_service

router = APIRouter(prefix="/api/v1", tags=["RAG & Language"])


@router.post("/query-rag")
def query_rag(payload: RagQuery):
    category, matched_content, ai_answer, grounded = rag_service.answer_query(payload.query)
    return {
        "query": payload.query,
        "matched_document": matched_content,
        "document_category": category,
        "ai_answer": ai_answer,
        "ai_grounded": grounded,
    }


@router.post("/translate-voice")
def translate_voice(payload: TranslationRequest):
    translated_text, ai_generated = translation_service.translate(
        payload.text, payload.source_lang, payload.target_lang
    )
    return {
        "original_text": payload.text,
        "source_lang": payload.source_lang,
        "target_lang": payload.target_lang,
        "translated_text": translated_text,
        "ai_generated": ai_generated,
    }


@router.post("/assistant/chat")
def assistant_chat(payload: ChatRequest):
    _, sop_context, _, _ = rag_service.answer_query(payload.message)
    reply, ai_generated = translation_service.assistant_reply(
        payload.message, payload.target_lang, sop_context
    )
    return {
        "session_id": payload.session_id,
        "message": payload.message,
        "reply": reply,
        "target_lang": payload.target_lang,
        "ai_generated": ai_generated,
    }


@router.get("/system/ai-status")
def ai_status():
    mode = gemini_service.get_mode()
    labels = {
        "API_KEY": "LIVE (Gemini Developer API)",
        "VERTEX_AI": "LIVE (Vertex AI Gemini)",
        "SIMULATION": "SIMULATION (rule-based fallback)",
    }
    return {
        "ai_enabled": gemini_service.is_ai_enabled(),
        "auth_mode": mode,
        "mode": labels.get(mode, mode),
    }
