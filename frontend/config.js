// SpectraFlow AI - Runtime configuration
// Default for direct/non-Docker local serving (e.g. `python -m http.server`).
// When run via Docker (docker-compose, Render, Cloud Run), the entrypoint
// script regenerates this file from config.js.template using the
// BACKEND_API_URL environment variable -- no rebuild needed to repoint it.
window.SPECTRAFLOW_CONFIG = {
  API_BASE_URL: "http://localhost:8000/api/v1"
};
