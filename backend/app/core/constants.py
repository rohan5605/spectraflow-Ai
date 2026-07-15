"""
Centralized constants for values referenced from more than one module.
Keeping these in a single source of truth avoids the classic bug this file
fixes: `orchestrator.py` used 0.45 as its "elevated crowd density" cutoff
while the frontend legend/gate coloring used 0.4 -- the two were silently
out of sync. Every module now imports from here instead of re-declaring
its own copy of the threshold.
"""

# --- Crowd density risk thresholds (0.0-1.0 scale) ---
# Must stay in sync with the equivalent JS constants in frontend/app.js
# (CROWD_DENSITY_WARNING_THRESHOLD / CROWD_DENSITY_CRITICAL_THRESHOLD).
CROWD_DENSITY_WARNING_THRESHOLD = 0.4
CROWD_DENSITY_CRITICAL_THRESHOLD = 0.75

# --- Sustainability ---
WASTE_BIN_PRIORITY_FILL_PERCENT = 80

# --- Accessibility ---
ACCESSIBILITY_ACK_ETA_MINUTES = 3

# --- Vision upload limits ---
MAX_UPLOAD_BYTES = 8 * 1024 * 1024  # 8 MB
ALLOWED_IMAGE_MIME_TYPES = frozenset({"image/jpeg", "image/png", "image/webp", "image/gif"})

# --- Gemini generation defaults ---
DEFAULT_TEMPERATURE = 0.4
DEFAULT_MAX_OUTPUT_TOKENS = 512

# --- Rate limiting ---
RATE_LIMIT_WINDOW_SECONDS = 60
RATE_LIMIT_MAX_REQUESTS = 120

# --- Pagination ---
DEFAULT_PAGE_SIZE = 100
MAX_PAGE_SIZE = 500
