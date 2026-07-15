import datetime
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app.api import incidents, intelligence, navigation, rag, telemetry, vision
from app.core.config import settings
from app.core.rate_limit import rate_limit_middleware
from app.data.db import init_db
from app.services import gemini_service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("spectraflow.main")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    mode = gemini_service.get_mode()
    logger.info("SpectraFlow AI backend starting in %s mode. Database initialized.", mode)
    yield
    logger.info("SpectraFlow AI backend shutting down.")


app = FastAPI(
    title=settings.APP_NAME,
    description="GenAI-Powered Multimodal Stadium Intelligence System for FIFA World Cup 2026",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Compress responses over 1KB -- meaningful savings on the larger JSON
# payloads (incident lists, POI catalogs, forecasts) with zero code changes
# at the call sites.
app.add_middleware(GZipMiddleware, minimum_size=1000)


@app.middleware("http")
async def apply_rate_limit(request: Request, call_next):
    return await rate_limit_middleware(request, call_next)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Baseline security headers on every API response (defense-in-depth;
    the frontend's nginx layer sets its own headers for static assets)."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    return response


app.include_router(incidents.router)
app.include_router(telemetry.router)
app.include_router(rag.router)
app.include_router(intelligence.router)
app.include_router(vision.router)
app.include_router(navigation.router)


@app.get("/")
def read_root():
    return {
        "status": "SpectraFlow AI Operational",
        "environment": settings.ENVIRONMENT,
        "ai_mode": gemini_service.get_mode(),
        "timestamp": datetime.datetime.now(datetime.UTC).isoformat(),
    }


@app.get("/healthz")
def healthz():
    """Cloud Run / uptime-check friendly health endpoint."""
    return {"status": "ok"}
