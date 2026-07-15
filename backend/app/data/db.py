"""
Real persistence layer using SQLAlchemy + SQLite.

Why SQLite for the hackathon build: zero external dependencies, file-based,
and the ORM layer below is written so swapping the engine URL for Cloud SQL
(Postgres) or Cloud Spanner in production is a one-line change — the rest
of the app talks to `db.py`/`models_orm.py`, never to raw SQL.

The file lives at backend/spectraflow.db and is created automatically on
first run. On Cloud Run, mount a GCS FUSE volume or attach Cloud SQL for a
production deployment; for the hackathon/demo this file persists across
container restarts as long as the same instance/volume is reused.
"""
import datetime
import os
import uuid

from sqlalchemy import JSON, Boolean, Column, Float, Integer, String, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL_OVERRIDE", "sqlite:///./spectraflow.db")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def new_id() -> str:
    return str(uuid.uuid4())


def now_iso() -> str:
    return datetime.datetime.now(datetime.UTC).isoformat()


class IncidentORM(Base):
    __tablename__ = "incidents"

    id = Column(String, primary_key=True, default=new_id)
    title = Column(String, nullable=False)
    description = Column(String, nullable=False)
    category = Column(String, nullable=False, index=True)
    severity = Column(String, nullable=False, index=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    location_details = Column(String, nullable=False)
    status = Column(String, default="OPEN", index=True)
    detected_by = Column(String, default="VOLUNTEER")
    ai_summary = Column(String, default="")
    suggested_actions = Column(JSON, default=list)
    ai_generated = Column(Boolean, default=False)
    created_at = Column(String, default=now_iso, index=True)
    updated_at = Column(String, default=now_iso)


class AccessibilityRequestORM(Base):
    __tablename__ = "accessibility_requests"

    id = Column(String, primary_key=True, default=new_id)
    request_type = Column(String, nullable=False)
    location_details = Column(String, nullable=False)
    notes = Column(String, default="")
    fan_name = Column(String, default="Guest")
    status = Column(String, default="ACKNOWLEDGED", index=True)
    eta_minutes = Column(Integer, default=3)
    created_at = Column(String, default=now_iso, index=True)


class WasteBinORM(Base):
    __tablename__ = "waste_bins"

    bin_id = Column(String, primary_key=True)
    location = Column(String, nullable=False)
    fill_percent = Column(Integer, default=0)
    updated_at = Column(String, default=now_iso)


class VisionAnalysisORM(Base):
    __tablename__ = "vision_analyses"

    id = Column(String, primary_key=True, default=new_id)
    filename = Column(String, default="")
    ai_summary = Column(String, default="")
    risk_level = Column(String, default="NORMAL")
    ai_generated = Column(Boolean, default=False)
    linked_incident_id = Column(String, nullable=True)
    created_at = Column(String, default=now_iso)


def init_db():
    Base.metadata.create_all(bind=engine)
    _seed_if_empty()


def _seed_if_empty():
    """Seeds the DB with the same demo incidents/bins used previously, only on first run."""
    session = SessionLocal()
    try:
        if session.query(IncidentORM).count() == 0:
            demo_incidents = [
                IncidentORM(
                    id="7a3b7c2b-6d0c-40ff-bd6f-0044b7d15a91",
                    title="Stairwell Bottle-neck Alert",
                    description="CCTV camera detection shows heavy passenger build-up and a fallen barricade blocking stairwell access at Gate B (Level 2). Egress flow rate is down by 45%.",
                    category="CROWD",
                    severity="HIGH",
                    latitude=49.2768,
                    longitude=-123.1120,
                    location_details="Gate B, East Staircase Level 2",
                    status="OPEN",
                    detected_by="AI_VISION",
                    ai_summary="Crowd density near Gate B east staircase is currently 4.8 people/sqm (critical threshold is 4.0). A plastic crowd barricade has collapsed, obstructing the pedestrian path.",
                    suggested_actions=[
                        "Dispatch Facility Crew Team C to clear/re-erect the fallen barricade immediately.",
                        "Instruct Security team at Sector B to temporarily slow ingress from Level 1 corridors.",
                        "Display alternate exit path to Gate C on dynamic visual display boards in Sector B.",
                    ],
                    ai_generated=True,
                    created_at=(datetime.datetime.now(datetime.UTC) - datetime.timedelta(minutes=4)).isoformat(),
                    updated_at=(datetime.datetime.now(datetime.UTC) - datetime.timedelta(minutes=4)).isoformat(),
                ),
                IncidentORM(
                    id="e4bb2520-21a4-4fbb-a1a7-548c7dbbc1c9",
                    title="Heat Distress at Concession Row 3",
                    description="Volunteer reported fan experiencing severe dizziness and heat fatigue near concession booth #14.",
                    category="MEDICAL",
                    severity="MEDIUM",
                    latitude=49.2775,
                    longitude=-123.1112,
                    location_details="Concession Area East, Booth 14",
                    status="OPEN",
                    detected_by="VOLUNTEER",
                    ai_summary="Fan experiencing symptoms of dehydration and heat distress. Language barriers present (Fan is native Portuguese speaker).",
                    suggested_actions=[
                        "Dispatch Medical Response Unit 2 with electrolytes and a wheelchair.",
                        "Notify Volunteer Hub coordinator in Sector East to assist with Portuguese translation.",
                    ],
                    ai_generated=True,
                    created_at=(datetime.datetime.now(datetime.UTC) - datetime.timedelta(minutes=12)).isoformat(),
                    updated_at=(datetime.datetime.now(datetime.UTC) - datetime.timedelta(minutes=10)).isoformat(),
                ),
            ]
            session.add_all(demo_incidents)

        if session.query(WasteBinORM).count() == 0:
            demo_bins = [
                WasteBinORM(bin_id="BIN-A1", location="Gate A Concourse", fill_percent=42),
                WasteBinORM(bin_id="BIN-B3", location="Concession Row 3 (Booth 14)", fill_percent=87),
                WasteBinORM(bin_id="BIN-C2", location="Gate C Plaza", fill_percent=61),
                WasteBinORM(bin_id="BIN-D1", location="VIP West Concourse", fill_percent=23),
            ]
            session.add_all(demo_bins)

        session.commit()
    finally:
        session.close()


def get_db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
