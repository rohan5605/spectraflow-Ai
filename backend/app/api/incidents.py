from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.agents import orchestrator
from app.core.constants import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE
from app.core.security import require_api_key
from app.data.db import IncidentORM, get_db, new_id, now_iso
from app.models.schemas import DispatchAction, IncidentCreate, IncidentUpdate

router = APIRouter(prefix="/api/v1/incidents", tags=["Incidents"])


def _serialize(inc: IncidentORM):
    return {
        "id": inc.id,
        "title": inc.title,
        "description": inc.description,
        "category": inc.category,
        "severity": inc.severity,
        "latitude": inc.latitude,
        "longitude": inc.longitude,
        "location_details": inc.location_details,
        "status": inc.status,
        "detected_by": inc.detected_by,
        "ai_summary": inc.ai_summary,
        "suggested_actions": inc.suggested_actions or [],
        "ai_generated": inc.ai_generated,
        "created_at": inc.created_at,
        "updated_at": inc.updated_at,
    }


@router.get("")
def get_incidents(
    db: Session = Depends(get_db),
    limit: int = Query(DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE, description="Max records to return"),
    offset: int = Query(0, ge=0, description="Number of records to skip"),
    status: str | None = Query(None, description="Filter by status, e.g. OPEN"),
):
    query = db.query(IncidentORM)
    if status:
        query = query.filter(IncidentORM.status == status)
    rows = query.order_by(IncidentORM.created_at.desc()).offset(offset).limit(limit).all()
    return [_serialize(r) for r in rows]


@router.post("")
def create_incident(incident: IncidentCreate, db: Session = Depends(get_db), _auth=Depends(require_api_key)):
    ai_summary, suggested_actions, ai_generated = orchestrator.analyze_incident(
        incident.title, incident.description, incident.category.value, incident.location_details
    )
    severity = "HIGH" if incident.category in ("MEDICAL", "SECURITY") else "MEDIUM"

    row = IncidentORM(
        id=new_id(),
        title=incident.title,
        description=incident.description,
        category=incident.category.value,
        severity=severity,
        latitude=incident.latitude,
        longitude=incident.longitude,
        location_details=incident.location_details,
        status="OPEN",
        detected_by=incident.detected_by.value,
        ai_summary=ai_summary,
        suggested_actions=suggested_actions,
        ai_generated=ai_generated,
        created_at=now_iso(),
        updated_at=now_iso(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _serialize(row)


@router.put("/{incident_id}")
def update_incident(incident_id: str, payload: IncidentUpdate, db: Session = Depends(get_db), _auth=Depends(require_api_key)):
    row = db.query(IncidentORM).filter(IncidentORM.id == incident_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Incident not found")
    row.status = payload.status.value
    row.updated_at = now_iso()
    db.commit()
    db.refresh(row)
    return _serialize(row)


@router.post("/{incident_id}/dispatch")
def dispatch_incident(incident_id: str, action: DispatchAction, db: Session = Depends(get_db), _auth=Depends(require_api_key)):
    row = db.query(IncidentORM).filter(IncidentORM.id == incident_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Incident not found")
    row.status = "DISPATCHED"
    row.updated_at = now_iso()
    db.commit()
    return {
        "status": "DISPATCHED",
        "incident_id": incident_id,
        "action_executed": action.action,
        "dispatched_time": now_iso(),
    }
