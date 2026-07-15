from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.constants import ALLOWED_IMAGE_MIME_TYPES, MAX_UPLOAD_BYTES
from app.core.security import require_api_key
from app.data.db import IncidentORM, VisionAnalysisORM, get_db, new_id, now_iso
from app.services import gemini_service

router = APIRouter(prefix="/api/v1/vision", tags=["Multimodal Vision"])

_VISION_SYSTEM_PROMPT = (
    "You are SpectraFlow AI's CCTV vision analyst for a FIFA World Cup 2026 stadium. "
    "Examine the image for: crowd density/bottlenecks, fallen barricades or trip hazards, "
    "unattended items, medical distress, or unsafe behavior. Respond in this exact format:\n"
    "RISK: <NORMAL|ELEVATED|CRITICAL>\n"
    "SUMMARY: <2-3 sentence professional observation>\n"
    "RECOMMENDATION: <one concrete action, or 'No action needed' if RISK is NORMAL>"
)


def _parse_vision_response(text: str):
    risk, summary, recommendation = "NORMAL", text.strip(), ""
    for line in text.splitlines():
        if line.upper().startswith("RISK:"):
            risk = line.split(":", 1)[1].strip().upper()
        elif line.upper().startswith("SUMMARY:"):
            summary = line.split(":", 1)[1].strip()
        elif line.upper().startswith("RECOMMENDATION:"):
            recommendation = line.split(":", 1)[1].strip()
    return risk, summary, recommendation


@router.post("/analyze")
async def analyze_frame(file: UploadFile = File(...), db: Session = Depends(get_db), _auth=Depends(require_api_key)):
    mime_type = file.content_type or "image/jpeg"
    if mime_type not in ALLOWED_IMAGE_MIME_TYPES:
        raise HTTPException(status_code=415, detail=f"Unsupported file type '{mime_type}'. Allowed: {sorted(ALLOWED_IMAGE_MIME_TYPES)}")

    image_bytes = await file.read()
    if len(image_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail=f"File too large. Max size is {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.")
    if len(image_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    # Sanitize filename: strip any path components and cap length before storing/displaying it
    import os as _os
    safe_filename = _os.path.basename(file.filename or "uploaded_frame.jpg")[:200] or "uploaded_frame.jpg"

    ai_text = gemini_service.analyze_image_bytes(image_bytes, mime_type, _VISION_SYSTEM_PROMPT)
    ai_generated = bool(ai_text)

    if ai_text:
        risk, summary, recommendation = _parse_vision_response(ai_text)
    else:
        # Deterministic fallback so the demo works with zero cloud credentials
        risk, summary = "ELEVATED", (
            f"Simulated vision analysis of '{safe_filename}': moderate crowd density detected near the "
            "camera's field of view with a partially obstructed walkway. Recommend a spot-check."
        )
        recommendation = "Dispatch a staff member to visually confirm and clear the walkway if needed."

    analysis = VisionAnalysisORM(
        id=new_id(),
        filename=safe_filename,
        ai_summary=summary,
        risk_level=risk,
        ai_generated=ai_generated,
        created_at=now_iso(),
    )

    linked_incident = None
    if risk in ("ELEVATED", "CRITICAL"):
        incident = IncidentORM(
            id=new_id(),
            title=f"Vision Alert: {risk.title()} risk detected",
            description=summary,
            category="CROWD" if risk == "ELEVATED" else "SECURITY",
            severity="HIGH" if risk == "CRITICAL" else "MEDIUM",
            latitude=49.2770,
            longitude=-123.1115,
            location_details="CCTV Camera Feed (uploaded frame)",
            status="OPEN",
            detected_by="AI_VISION",
            ai_summary=summary,
            suggested_actions=[recommendation] if recommendation else [],
            ai_generated=ai_generated,
            created_at=now_iso(),
            updated_at=now_iso(),
        )
        db.add(incident)
        linked_incident = incident.id
        analysis.linked_incident_id = incident.id

    db.add(analysis)
    db.commit()

    return {
        "id": analysis.id,
        "filename": analysis.filename,
        "risk_level": risk,
        "ai_summary": summary,
        "recommendation": recommendation,
        "ai_generated": ai_generated,
        "linked_incident_id": linked_incident,
    }


@router.get("/history")
def vision_history(db: Session = Depends(get_db)):
    rows = db.query(VisionAnalysisORM).order_by(VisionAnalysisORM.created_at.desc()).limit(20).all()
    return [
        {
            "id": r.id, "filename": r.filename, "ai_summary": r.ai_summary,
            "risk_level": r.risk_level, "ai_generated": r.ai_generated,
            "linked_incident_id": r.linked_incident_id, "created_at": r.created_at,
        }
        for r in rows
    ]
