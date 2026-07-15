from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class IncidentCategory(str, Enum):
    CROWD = "CROWD"
    MEDICAL = "MEDICAL"
    SECURITY = "SECURITY"
    SUSTAINABILITY = "SUSTAINABILITY"


class IncidentStatus(str, Enum):
    OPEN = "OPEN"
    DISPATCHED = "DISPATCHED"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


class DetectionSource(str, Enum):
    VOLUNTEER = "VOLUNTEER"
    AI_VISION = "AI_VISION"
    SECURITY_STAFF = "SECURITY_STAFF"
    FAN_REPORT = "FAN_REPORT"


class AccessibilityRequestType(str, Enum):
    WHEELCHAIR = "WHEELCHAIR"
    SIGN_LANGUAGE = "SIGN_LANGUAGE"
    SENSORY_FRIENDLY = "SENSORY_FRIENDLY"
    VISUAL_AID = "VISUAL_AID"
    OTHER = "OTHER"


class IncidentCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=3, max_length=2000)
    category: IncidentCategory
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    location_details: str = Field(..., min_length=1, max_length=200)
    detected_by: DetectionSource = DetectionSource.VOLUNTEER


class IncidentUpdate(BaseModel):
    status: IncidentStatus


class DispatchAction(BaseModel):
    action: str = Field(..., min_length=1, max_length=500)


class RagQuery(BaseModel):
    query: str = Field(..., min_length=1, max_length=1000)


class TranslationRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)
    source_lang: str = Field("auto", max_length=10)
    target_lang: str = Field(..., max_length=10)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    target_lang: str = Field("en", max_length=10)
    session_id: Optional[str] = Field(None, max_length=100)


class AccessibilityRequestCreate(BaseModel):
    request_type: AccessibilityRequestType
    location_details: str = Field(..., min_length=1, max_length=200)
    notes: Optional[str] = Field("", max_length=500)
    fan_name: Optional[str] = Field("Guest", max_length=100)
