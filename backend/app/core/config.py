"""
SpectraFlow AI - Configuration
Centralizes environment-driven settings so the same codebase runs:
  - locally with no GCP credentials (falls back to rule-based simulation)
  - on Cloud Run with a service account that has Vertex AI User role (real Gemini calls)
"""
import os


class Settings:
    # --- GCP / Vertex AI ---
    GCP_PROJECT_ID: str = os.getenv("GCP_PROJECT_ID", "")
    GCP_LOCATION: str = os.getenv("GCP_LOCATION", "us-central1")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.0-flash-001")
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "text-embedding-004")

    # --- Gemini Developer API (host-agnostic alternative to Vertex AI;
    #     works on Render, Railway, Fly.io, or any host -- not just GCP) ---
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")

    # --- Write-endpoint protection (optional) ---
    # If set, POST/PUT requests to mutating endpoints (creating incidents,
    # dispatching, uploading vision frames, filing accessibility requests)
    # must include a matching `X-API-Key` header. Left empty by default so
    # the app stays a zero-friction, fully open demo/grading experience;
    # set this in production to require authenticated writes.
    ADMIN_API_KEY: str = os.getenv("ADMIN_API_KEY", "")

    # --- App ---
    APP_NAME: str = "SpectraFlow AI Backend"
    APP_VERSION: str = "2.0.0"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")  # development | staging | production

    # --- CORS ---
    CORS_ORIGINS: list = [
        o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()
    ]

    # --- Server ---
    PORT: int = int(os.getenv("PORT", "8080"))  # Cloud Run injects PORT=8080


settings = Settings()
