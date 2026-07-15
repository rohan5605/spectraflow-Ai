from fastapi import APIRouter

from app.data.store import GATE_TELEMETRY

router = APIRouter(prefix="/api/v1/gates", tags=["Telemetry"])


@router.get("/telemetry")
def get_telemetry():
    return GATE_TELEMETRY
