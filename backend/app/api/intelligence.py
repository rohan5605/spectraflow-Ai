from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.agents import orchestrator
from app.core.constants import (
    ACCESSIBILITY_ACK_ETA_MINUTES,
    DEFAULT_PAGE_SIZE,
    MAX_PAGE_SIZE,
    WASTE_BIN_PRIORITY_FILL_PERCENT,
)
from app.core.security import require_api_key
from app.data.db import AccessibilityRequestORM, WasteBinORM, get_db, new_id, now_iso
from app.data.store import GATE_TELEMETRY
from app.models.schemas import AccessibilityRequestCreate

router = APIRouter(prefix="/api/v1", tags=["Operational Intelligence"])


@router.get("/crowd/predict")
def predict_crowd(horizon_minutes: int = 30):
    forecasts = orchestrator.predict_crowd(GATE_TELEMETRY, horizon_minutes)
    narrative = orchestrator.narrate_forecast(forecasts)
    return {"horizon_minutes": horizon_minutes, "forecasts": forecasts, "ai_narrative": narrative}


@router.get("/transit/optimize")
def optimize_transit():
    recommendations = orchestrator.optimize_transit(GATE_TELEMETRY)
    return {"fleet_size": 8, "recommendations": recommendations}


@router.get("/sustainability/bins")
def get_bins(db: Session = Depends(get_db)):
    rows = db.query(WasteBinORM).all()
    bins = [{"bin_id": b.bin_id, "location": b.location, "fill_percent": b.fill_percent} for b in rows]
    flagged = [b for b in bins if b["fill_percent"] >= WASTE_BIN_PRIORITY_FILL_PERCENT]
    return {
        "bins": bins,
        "priority_dispatch": [
            {"bin_id": b["bin_id"], "location": b["location"], "action": "Dispatch cleaning crew immediately"}
            for b in flagged
        ],
    }


@router.get("/accessibility/requests")
def list_accessibility_requests(
    db: Session = Depends(get_db),
    limit: int = Query(DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    offset: int = Query(0, ge=0),
):
    rows = (
        db.query(AccessibilityRequestORM)
        .order_by(AccessibilityRequestORM.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [
        {
            "id": r.id, "request_type": r.request_type, "location_details": r.location_details,
            "notes": r.notes, "fan_name": r.fan_name, "status": r.status,
            "eta_minutes": r.eta_minutes, "created_at": r.created_at,
        }
        for r in rows
    ]


@router.post("/accessibility/requests")
def create_accessibility_request(payload: AccessibilityRequestCreate, db: Session = Depends(get_db), _auth=Depends(require_api_key)):
    row = AccessibilityRequestORM(
        id=new_id(),
        request_type=payload.request_type.value,
        location_details=payload.location_details,
        notes=payload.notes,
        fan_name=payload.fan_name,
        status="ACKNOWLEDGED",
        eta_minutes=ACCESSIBILITY_ACK_ETA_MINUTES,
        created_at=now_iso(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {
        "id": row.id, "request_type": row.request_type, "location_details": row.location_details,
        "notes": row.notes, "fan_name": row.fan_name, "status": row.status,
        "eta_minutes": row.eta_minutes, "created_at": row.created_at,
    }


@router.put("/accessibility/requests/{request_id}")
def update_accessibility_request(request_id: str, status: str, db: Session = Depends(get_db), _auth=Depends(require_api_key)):
    row = db.query(AccessibilityRequestORM).filter(AccessibilityRequestORM.id == request_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Accessibility request not found")
    row.status = status
    db.commit()
    return {"id": row.id, "status": row.status}
