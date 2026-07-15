from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.data.stadium_map import STADIUM_POIS
from app.services import navigation_service

router = APIRouter(prefix="/api/v1/navigate", tags=["Navigation"])


class NavigateRequest(BaseModel):
    current_x: float = Field(50, description="Fan's current X position on the 0-100 concourse grid")
    current_y: float = Field(50, description="Fan's current Y position on the 0-100 concourse grid")
    current_level: int = Field(1, description="Fan's current floor level")
    destination_query: str = Field(..., description="Natural language destination, e.g. 'nearest restroom' or 'Gate C'")


@router.get("/pois")
def list_pois():
    return STADIUM_POIS


@router.post("")
def navigate(payload: NavigateRequest):
    return navigation_service.get_directions(
        payload.current_x, payload.current_y, payload.current_level, payload.destination_query
    )
