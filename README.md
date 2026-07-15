# SpectraFlow AI
### GenAI-Powered Multimodal Stadium Intelligence System — FIFA World Cup 2026

SpectraFlow AI is a Venue Operations Command Center + Volunteer/Fan Support Platform, built GCP-first (Cloud Run + Vertex AI) but deployable on **any Docker-friendly host** (Render, Railway, Fly.io) via a plain Gemini API key. It fuses **Gemini (multimodal LLM)**, a **RAG knowledge layer** over official SOPs, **autonomous agent orchestration**, **predictive analytics**, **multilingual Speech/Text AI**, and **GenAI-powered wayfinding** into one operational brain that makes stadiums safer, faster, greener, and more inclusive during the tournament.

This repo directly covers all 8 pillars of the brief: **navigation** (`/api/v1/navigate` — natural-language wayfinding), **crowd management** (density telemetry + prediction), **accessibility** (concierge requests), **transportation** (shuttle optimization), **sustainability** (waste-bin monitoring), **multilingual assistance** (Gemini translation), **operational intelligence** (the full dashboard), and **real-time decision support** (AI-drafted, human-approved incident dispatch).

This repo is **implementation-ready**: real Vertex AI Gemini calls in production, and a deterministic rule-based fallback so the exact same code runs offline with zero setup (great for demos, CI, or judges without GCP access).

---

## 1. Problem Analysis & Stakeholders

| Stakeholder | Core Pain Points |
|---|---|
| **Fans** | Language barriers, can't find seats/gates/restrooms, long queues, no real-time info on egress/transit, accessibility gaps, safety anxiety in crowds |
| **Organizers / Command Center** | Fragmented dashboards, reactive (not predictive) decisions, no unified incident pipeline, slow cross-team coordination |
| **Volunteers** | No live task routing, language gaps with fans, no contextual SOP lookup, manual reporting |
| **Vendors / Concessions** | No demand forecasting, waste/queue overflow, delayed restocking signals |
| **Security Staff** | Manual CCTV monitoring, delayed threat detection, no automated evidence trail |
| **Medical Teams** | Delayed reporting from the field, translation lag with international fans, unclear routing to nearest unit |
| **Stadium Management** | No predictive crowd/egress modelling, sustainability tracking is manual, post-event reporting is slow |

---

## 2. Idea Brainstorm (20 GenAI Concepts, Ranked)

| # | Idea | Innovation | Feasibility | Business Value | Complexity | Hackathon Score |
|---|---|---|---|---|---|---|
| 1 | **Unified Multimodal Command Center (chosen)** | ★★★★★ | ★★★★ | ★★★★★ | ★★★★★ | **Winner** |
| 2 | CCTV Gemini Vision bottleneck/hazard detection | ★★★★★ | ★★★★ | ★★★★★ | ★★★★★ | High |
| 3 | Autonomous multi-agent dispatch (LangGraph-style) | ★★★★★ | ★★★★ | ★★★★ | ★★★★★ | High |
| 4 | RAG over stadium SOPs, grounded Q&A | ★★★★ | ★★★★★ | ★★★★ | ★★★ | High |
| 5 | Real-time multilingual voice translation for volunteers | ★★★★ | ★★★★ | ★★★★★ | ★★★ | High |
| 6 | Predictive crowd/egress forecasting | ★★★★★ | ★★★ | ★★★★★ | ★★★★ | High |
| 7 | Transit/shuttle allocation optimizer | ★★★★ | ★★★★ | ★★★★ | ★★★ | Medium-High |
| 8 | Sustainability: AI waste-bin monitoring & routing | ★★★ | ★★★★★ | ★★★ | ★★ | Medium |
| 9 | Accessibility concierge (wheelchair/sign-language/sensory routing) | ★★★★ | ★★★★ | ★★★★ | ★★★ | High (differentiator) |
| 10 | Fan-facing GenAI seat/wayfinding chatbot | ★★★ | ★★★★★ | ★★★ | ★★ | Medium (commoditized) |
| 11 | AI-generated post-incident reports for management | ★★★★ | ★★★★ | ★★★ | ★★★ | Medium |
| 12 | Sentiment analysis of social media around the venue | ★★★ | ★★★ | ★★★ | ★★★ | Medium |
| 13 | Dynamic digital signage content generation | ★★★ | ★★★★ | ★★★ | ★★ | Medium |
| 14 | AI-based volunteer shift/task auto-assignment | ★★★ | ★★★★ | ★★★★ | ★★★ | Medium |
| 15 | Vendor demand forecasting (concessions) | ★★★ | ★★★ | ★★★★ | ★★★ | Medium |
| 16 | Lost-and-found visual matching (Gemini Vision) | ★★★★ | ★★★ | ★★★ | ★★★ | Medium |
| 17 | Noise/decibel + fan-mood ambient monitoring | ★★ | ★★★ | ★★ | ★★ | Low |
| 18 | Drone-feed integration for perimeter security | ★★★★ | ★★ | ★★★★ | ★★★★★ | Low feasibility for hackathon |
| 19 | AI ticket-fraud / re-sale anomaly detection | ★★★ | ★★★ | ★★★★ | ★★★ | Medium |
| 20 | Carbon-footprint calculator per fan journey | ★★★ | ★★★★ | ★★★ | ★★ | Medium |

### Why the Unified Command Center wins
It's the only idea that **subsumes and orchestrates** the other high-value ideas (vision detection, RAG, agents, prediction, multilingual support, accessibility, sustainability) into a single coherent, demoable product — instead of shipping five disconnected mini-tools. It maximizes technical complexity *and* real-world impact *and* is the most "unfakeable" (judges can't dismiss it as "just a chatbot").

---

## 3. System Architecture

```
 [CCTV / IoT Sensors]                [Fan & Volunteer Mobile/Web Clients]
         │                                        │
         ▼                                        ▼
 ┌───────────────┐                     ┌─────────────────────┐
 │  Cloud Run    │◄───REST/JSON───────►│  Cloud Run (nginx)   │
 │  FastAPI      │                     │  Static Frontend PWA │
 │  Backend      │                     └─────────────────────┘
 └──────┬────────┘
        │
        ├──► app/services/gemini_service.py ───► Vertex AI Gemini (2.0 Flash)
        ├──► app/services/rag_service.py ───────► Vertex AI Text Embeddings + SOP corpus (Vector Search stand-in)
        ├──► app/services/translation_service.py ► Gemini-powered multilingual translation
        ├──► app/agents/orchestrator.py ─────────► Category-specific agent prompts (Crowd/Medical/Security/Sustainability)
        │                                          + predictive crowd model + transit optimizer
        └──► app/data/store.py ──────────────────► In-memory store (swap-in target: Cloud Spanner + BigQuery)
```

**Design principle — Live/Simulation duality:** every AI-touching service (`gemini_service`, `rag_service`, `translation_service`) tries Vertex AI first and **transparently falls back** to deterministic logic if no `GCP_PROJECT_ID`/credentials are present. This means:
- Judges can clone and `docker-compose up` with **zero cloud setup** and see a fully working demo.
- The **same image**, deployed to Cloud Run with a service account, **automatically upgrades to real GenAI** — no code changes.

### Tech Stack

| Layer | Technology |
|---|---|
| LLM / Multimodal | **Gemini 2.0 Flash** via the unified `google-genai` SDK — works in either **API-key mode** (host-agnostic) or **Vertex AI mode** (GCP-native ADC), same code path. Gemini Vision for CCTV frame analysis |
| Embeddings / RAG | Gemini `text-embedding-004` (same dual-mode SDK), cosine-similarity retrieval (stand-in for **Vertex AI Vector Search** at scale) |
| Agent orchestration | Category-routed system prompts today; designed to lift-and-shift into **LangGraph** for stateful multi-agent workflows |
| Backend | **FastAPI** (Python 3.11), Pydantic v2, Uvicorn |
| Data layer (target) | **Cloud Spanner** (transactional incidents/dispatch), **BigQuery** (historical telemetry + crowd-model training) |
| Frontend | Vanilla JS + HTML/CSS PWA (Operator Command Center, Volunteer Hub, RAG Sandbox, Simulator, Operational Intelligence) |
| Hosting | **Cloud Run** (primary target, serverless, scale-to-zero) — also deployable on **Render**, Railway, or Fly.io via the same Dockerfiles + a Gemini API key |
| CI/CD | **Cloud Build** (`cloudbuild.yaml`) or manual `deploy.sh` |
| IAM | Cloud Run service account granted `roles/aiplatform.user` |

### Beyond "just a chatbot" — how GenAI is really used
1. **Multimodal AI**: `gemini_service.analyze_image_bytes()` sends CCTV frames + a vision prompt to Gemini to detect obstructions, density, and hazards (Feature #2).
2. **AI Agents**: `orchestrator.analyze_incident()` routes to a persona (CrowdAgent/MedicalAgent/SecurityAgent/SustainabilityAgent) with a distinct system prompt and structured output contract (`ACTIONS:` parsing) — a lightweight, dependency-free stand-in for a LangGraph state machine.
3. **RAG**: `rag_service.py` embeds the official SOP corpus and grounds every answer in retrieved text — Gemini is instructed to refuse rather than hallucinate if the excerpt doesn't cover the question.
4. **Predictive analytics**: `orchestrator.predict_crowd()` extrapolates live telemetry trend lines into a 15/30-minute forecast (interface-compatible with a future BigQuery ML / Vertex AI Forecasting model).
5. **Real-time decision intelligence**: `orchestrator.narrate_forecast()` asks Gemini to turn a JSON forecast into a 3-sentence operator briefing — decision support, not just data display.
6. **Speech/Language AI**: `translation_service.py` does live Gemini-powered translation and multilingual assistant replies (10 languages).
7. **GenAI wayfinding**: `navigation_service.py` matches a fan's free-text request ("nearest restroom", "how do I get to Gate C") to a stadium POI — using weighted keyword scoring with Gemini as a disambiguator for ambiguous queries — then asks Gemini to phrase natural turn-by-turn directions referencing distance, ETA, and floor changes.

---

## 4. User Journeys (abridged)

- **Fan (non-English speaker)**: opens Volunteer Hub → selects native language → speaks/types → Gemini-grounded reply in their language → if unresolved, escalated to a human volunteer with full context attached.
- **Volunteer**: receives a task card (auto-generated from an incident) → taps for turn-by-turn routing avoiding the congested zone → marks complete → task feeds back into the Operator dashboard.
- **Command Center Operator**: sees a live incident feed with AI severity + AI summary + 3 suggested actions → reviews (Human-in-the-Loop) → clicks **Dispatch** → push notification lands on the right volunteer's device.
- **Security staff**: CCTV feed flags an anomaly → incident auto-created as `SECURITY`, `AI_VISION`-detected → SecurityAgent persona drafts containment steps grounded in SOP.
- **Medical team**: volunteer-reported incident auto-translates fan's language, drafts triage checklist, and reserves the nearest Mobile First Aid Unit.
- **Sustainability crew**: bin fill-level crosses 80% → auto-flagged in Operational Intelligence tab → cleaning crew dispatched.
- **Transit planner**: opens Operational Intelligence → sees live shuttle allocation recommendation driven by real gate queue telemetry.

---

## 5. API Reference (implemented, see `/docs` for live Swagger)

| Method | Path | Purpose | Auth* |
|---|---|---|---|
| GET | `/` | Health + AI mode status | — |
| GET | `/healthz` | Cloud Run health probe | — |
| GET | `/api/v1/incidents?limit=&offset=&status=` | List incidents (paginated, filterable) | — |
| POST | `/api/v1/incidents` | Create incident → AI agent analysis + suggested actions | 🔒 |
| PUT | `/api/v1/incidents/{id}` | Update status | 🔒 |
| POST | `/api/v1/incidents/{id}/dispatch` | Operator-approved dispatch (HITL) | 🔒 |
| GET | `/api/v1/gates/telemetry` | Live gate flow/density | — |
| POST | `/api/v1/navigate` | **GenAI wayfinding** — natural-language destination → matched POI + AI turn-by-turn directions | — |
| GET | `/api/v1/navigate/pois` | List all stadium points of interest | — |
| POST | `/api/v1/query-rag` | Grounded SOP Q&A | — |
| POST | `/api/v1/translate-voice` | Multilingual translation | — |
| POST | `/api/v1/assistant/chat` | RAG-grounded multilingual fan assistant | — |
| GET | `/api/v1/crowd/predict?horizon_minutes=30` | Predictive crowd forecast + AI narrative | — |
| GET | `/api/v1/transit/optimize` | Shuttle/bus allocation recommendation | — |
| GET | `/api/v1/sustainability/bins` | Waste bin telemetry + priority dispatch | — |
| GET | `/api/v1/accessibility/requests?limit=&offset=` | List accessibility requests (paginated) | — |
| POST | `/api/v1/accessibility/requests` | File an accessibility concierge request | 🔒 |
| PUT | `/api/v1/accessibility/requests/{id}` | Update request status | 🔒 |
| POST | `/api/v1/vision/analyze` | **Real Gemini Vision** image upload — crowd/hazard detection, auto-creates incidents | 🔒 |
| GET | `/api/v1/vision/history` | Recent vision analyses | — |
| GET | `/api/v1/system/ai-status` | LIVE vs SIMULATION mode indicator | — |

*🔒 = requires `X-API-Key` header **only if** `ADMIN_API_KEY` is set on the server; unset by default (open demo mode).

### Data model (SQLite-backed, Cloud Spanner-ready)
`Incident(id, title, description, category, severity, lat, lng, location_details, status, detected_by, ai_summary, suggested_actions[], ai_generated, created_at, updated_at)` · `GateTelemetry(gate_name, current_flow_rate, queue_length, wait_time_minutes, crowd_density_score, trend_per_5min)` · `WasteBin(bin_id, location, fill_percent)` · `AccessibilityRequest(id, request_type, location_details, notes, fan_name, status, eta_minutes, created_at)`

---

## 6. Testing, Validation & Accessibility

**Automated backend tests** (45 tests, `backend/tests/`, pytest): health/status endpoints, full incident lifecycle (create → update → dispatch → 404 handling), RAG grounding across categories, translation/assistant chat, navigation (including the nearest-POI tie-break logic and a regression test for a real threshold-consistency bug — see Code Quality below), vision analysis + history, accessibility request lifecycle, sustainability bin flagging, crowd prediction, transit optimization, optional API-key write-protection (both open-mode and enforced-mode), file-upload validation, pagination, security headers, and the caching layer (unit tests + integration tests proving repeated identical queries hit the cache instead of re-calling Gemini). Run locally:
```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

**Code quality tooling**: `ruff` (configured in `ruff.toml`) enforces import ordering and catches unused imports/undefined names; the codebase passes with zero warnings. Run locally: `ruff check app/ tests/`. All "magic number" thresholds (crowd density cutoffs, upload size limits, rate-limit windows, pagination defaults) live in one file, `app/core/constants.py`, instead of being re-declared per-module — this is more than tidiness: it caught and fixed a real bug where the crowd-forecast backend used `0.45` as its "elevated" cutoff while the frontend legend/gate coloring used `0.4`, so the two silently disagreed at the boundary. `tests/test_intelligence_features.py::test_crowd_risk_threshold_matches_shared_constant` regression-tests the fix.

**Input validation**: all API request bodies use strict Pydantic schemas — enum-constrained fields (`category`, `status`, `detected_by`, `request_type` can only be one of a fixed set of values, not arbitrary strings), length limits on free text, and geographic bounds on latitude/longitude. Invalid input returns a proper `422` rather than silently corrupting data.

**Security hardening**:
- **XSS prevention**: every user-supplied or AI-generated string (incident titles/descriptions, uploaded filenames, chat messages, RAG/vision/navigation AI output) is passed through an `escapeHtml()` sanitizer before being inserted into the DOM — closing a stored-XSS gap where a crafted incident title like `<img src=x onerror=...>` would otherwise execute.
- **Optional write-endpoint authentication**: setting `ADMIN_API_KEY` requires every mutating request (create/update incident, dispatch, file an accessibility request, upload a vision frame) to include a matching `X-API-Key` header, enforced by a reusable `require_api_key` dependency (`app/core/security.py`). Left unset by default so judges/graders can exercise every endpoint with zero setup. **Scope note, stated plainly**: a single shared key baked into a `.env` file deters casual abuse of a public demo API; it is not a substitute for real per-user authentication (OAuth/JWT) in a production system handling sensitive operational data — that's on the roadmap below.
- **Rate limiting**: an in-memory sliding-window limiter (`app/core/rate_limit.py`) caps each client to 120 requests/minute, returning `429` with a `Retry-After` header past that. Single-instance today; the interface is written so swapping in a shared Redis-backed store for multi-instance deployments doesn't touch any call site.
- **File upload hardening**: `/api/v1/vision/analyze` enforces an 8 MB size cap, an image-MIME-type allowlist, and filename sanitization (strips path components) before storing or displaying the name.
- **Security response headers**: `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, and a restrictive `Permissions-Policy` are set on every API response via FastAPI middleware.
- **Dependency pinning**: `requirements.txt` uses compatible-release (`~=`) specifiers at the minor-version level — blocking an untested major-version bump (the real supply-chain risk) while still resolving current patch releases, instead of a wide-open `>=` that silently accepts anything.
- **CORS** defaults to `*` for zero-friction local/demo use, but `deploy.sh`/`cloudbuild.yaml` automatically narrow it to the deployed frontend's exact origin in production.

**Efficiency**:
- `incidents` and `accessibility_requests` list endpoints support `limit`/`offset` pagination (capped at 500/request) plus a `status` filter on incidents, and their `status`/`category`/`created_at` columns are indexed — keeping query cost flat as data grows instead of always scanning + returning the full table.
- `GZipMiddleware` compresses any response over 1KB, cutting payload size on the larger JSON responses (incident lists, POI catalog, forecasts) with no call-site changes.
- **Caching layer** (`app/core/cache.py`): a small bounded LRU cache scoped to genuinely idempotent operations — repeated identical RAG questions and repeated identical translations are served without a second Gemini round-trip. Deliberately *not* a blanket cache-everything decorator: incident analysis and chat replies are excluded on purpose (each incident should be judged independently, and only successful AI responses are ever cached, so a transient failure is never "stuck" cached).

**Frontend accessibility (WCAG-aligned)**: semantic `role="tablist"/"tab"/"tabpanel"` on the main navigation with `aria-selected` state management, `aria-live="polite"` regions on all AI-response containers (chat, RAG sandbox, navigation, vision results) so screen readers announce updates, `aria-label`/`<label>` pairing on every form control (previously placeholder-only), `aria-hidden="true"` on decorative icons, and visible `:focus-visible` outlines for full keyboard navigation.

## 7. Unique Features Most Teams Won't Build
- **Live/Simulation duality** — the exact same code path runs demoable offline and production-grade on GCP; most teams hard-code either mocks or a fragile live-only call.
- **Human-in-the-Loop dispatch contract** — AI drafts, operator approves; explicitly designed against Gemini hallucination risk in safety-critical flows.
- **Grounded-refusal RAG** — the assistant is instructed to say "I don't know" rather than hallucinate SOPs, which is rare in hackathon RAG demos.
- **Accessibility concierge as a first-class module**, not an afterthought.
- **Predictive narrative generation** — turning a forecast array into a human-readable operator briefing via Gemini, not just a chart.

---

## 8. KPIs

| KPI | Target |
|---|---|
| Incident detection-to-dispatch time | < 90 seconds |
| RAG answer grounding rate | > 95% grounded in official SOP |
| Multilingual resolution rate (no human escalation needed) | > 70% |
| Predicted vs actual gate density error | < 10% (30-min horizon) |
| Accessibility request acknowledgment time | < 3 minutes |
| Waste bin overflow incidents | -60% vs manual monitoring baseline |

---

## 9. Monetization & Scalability
1. **Stadium Operator SaaS** — per-venue, per-tournament-day licensing.
2. **Municipal Transit Sync** — cities pay an integration tariff to sync buses/subway with live egress data.
3. **Post-tournament reuse** — same stack generalizes to concerts, airports, transit hubs, theme parks, and future FIFA/Olympic cycles with zero architectural change (only the SOP corpus and gate topology need re-indexing).

---

## 10. Known Limitations & Roadmap
- **Current**: **SQLite persistence** (real, restart-safe) for incidents, accessibility requests, waste bins, and vision analyses → **Next**: Cloud SQL (Postgres) or Cloud Spanner for multi-instance horizontal scaling (the ORM layer in `app/data/db.py` is written so this is a one-line engine URL change).
- **Current**: **Real Gemini Vision image analysis** via `/api/v1/vision/analyze` — upload any camera frame and get a genuine multimodal AI risk assessment that can auto-create an incident → **Next**: live Pub/Sub ingestion pipeline from camera gateways instead of manual upload.
- **Current**: cosine-similarity RAG over 6 documents → **Next**: full Vertex AI Vector Search index over the complete FIFA Stadium Operations Guidelines corpus.
- **Current**: rule-based crowd forecasting → **Next**: BigQuery ML / Vertex AI Forecasting trained on historical telemetry.
- **Current**: optional shared-secret protection (`ADMIN_API_KEY`) on write endpoints, off by default → **Next**: real per-user auth (Firebase Auth / Identity-Aware Proxy) with role-based access (operator vs. volunteer vs. fan) instead of one shared key.

---

## 11. Deploying to Google Cloud Platform

### Prerequisites
```bash
gcloud auth login
gcloud config set project YOUR_GCP_PROJECT_ID
```

### Option A — One command (recommended)
```bash
chmod +x deploy.sh
./deploy.sh YOUR_GCP_PROJECT_ID us-central1
```
This script: enables required APIs → creates an Artifact Registry repo → builds & pushes both containers → deploys backend and frontend to **Cloud Run** → grants the backend's service account `roles/aiplatform.user` (so Gemini calls work) → wires the frontend's config to the live backend URL → locks CORS down to the frontend origin.

### Option B — Cloud Build CI/CD
```bash
gcloud builds submit --config cloudbuild.yaml \
  --substitutions=_REGION=us-central1,_REPO=spectraflow
```
Connect this repo to a **Cloud Build Trigger** on `main` for automatic redeploys on every push.

### Option C — Manual, step by step
```bash
# 1. Enable APIs
gcloud services enable run.googleapis.com cloudbuild.googleapis.com \
  artifactregistry.googleapis.com aiplatform.googleapis.com

# 2. Artifact Registry
gcloud artifacts repositories create spectraflow --repository-format=docker --location=us-central1

# 3. Build & push backend
gcloud auth configure-docker us-central1-docker.pkg.dev
docker build -t us-central1-docker.pkg.dev/YOUR_GCP_PROJECT_ID/spectraflow/backend:latest ./backend
docker push us-central1-docker.pkg.dev/YOUR_GCP_PROJECT_ID/spectraflow/backend:latest

# 4. Deploy backend
gcloud run deploy spectraflow-backend \
  --image=us-central1-docker.pkg.dev/YOUR_GCP_PROJECT_ID/spectraflow/backend:latest \
  --region=us-central1 --allow-unauthenticated \
  --set-env-vars=GCP_PROJECT_ID=YOUR_GCP_PROJECT_ID,GCP_LOCATION=us-central1,ENVIRONMENT=production

# 5. Grant Vertex AI access to the Cloud Run service account
gcloud projects add-iam-policy-binding YOUR_GCP_PROJECT_ID \
  --member="serviceAccount:PROJECT_NUMBER-compute@developer.gserviceaccount.com" \
  --role="roles/aiplatform.user"

# 6. Point frontend/config.js at the backend URL printed above, then build & deploy frontend
docker build -t us-central1-docker.pkg.dev/YOUR_GCP_PROJECT_ID/spectraflow/frontend:latest ./frontend
docker push us-central1-docker.pkg.dev/YOUR_GCP_PROJECT_ID/spectraflow/frontend:latest
gcloud run deploy spectraflow-frontend \
  --image=us-central1-docker.pkg.dev/YOUR_GCP_PROJECT_ID/spectraflow/frontend:latest \
  --region=us-central1 --allow-unauthenticated
```

### Verifying LIVE mode
```bash
curl https://YOUR-BACKEND-URL/api/v1/system/ai-status
# {"ai_enabled": true, "mode": "LIVE (Vertex AI Gemini)"}
```
If it still says `SIMULATION`, double-check `GCP_PROJECT_ID` is set on the Cloud Run service and the service account has `roles/aiplatform.user`.

---

## 12. Deploying to Render (or any non-GCP host)

Since the Gemini auth layer supports a plain **API key** (not just GCP service accounts), this same codebase deploys cleanly to **Render**, Railway, Fly.io, or any Docker-friendly host — not just Cloud Run.

### Option A — Render Blueprint (one click)
1. Push this repo to GitHub.
2. Get a free Gemini API key at **https://aistudio.google.com/apikey**.
3. In the Render dashboard: **New +** → **Blueprint**, point it at the repo. Render reads `render.yaml` and provisions both services.
4. On the `spectraflow-backend` service, set the `GEMINI_API_KEY` environment variable (marked `sync: false` in the blueprint, so Render prompts you for it).
5. Render assigns both services a `*.onrender.com` URL. Copy the backend's URL, then on `spectraflow-frontend` set `BACKEND_API_URL` to `https://spectraflow-backend-xxxx.onrender.com/api/v1` (the frontend's `40-generate-config.sh` picks this up at container start — no rebuild needed).
6. Optionally tighten the backend's `CORS_ORIGINS` env var to the frontend's exact `.onrender.com` URL.

### Option B — Manual (two Web Services)
1. **New +** → **Web Service** → connect the repo → set **Root Directory** to `backend`, Render auto-detects the Dockerfile. Add env var `GEMINI_API_KEY`.
2. **New +** → **Web Service** → same repo → **Root Directory** `frontend`. Add env var `BACKEND_API_URL` = the backend service's URL + `/api/v1`.
3. Done — no `gcloud`, no service accounts, no Artifact Registry.

**Why this works without Vertex AI**: `gemini_service.py` checks `GEMINI_API_KEY` first (Gemini Developer API, works anywhere) and only falls back to Vertex AI's GCP-only Application Default Credentials if that's unset — see `/api/v1/system/ai-status` to confirm which mode is active after deploying (`API_KEY`, `VERTEX_AI`, or `SIMULATION`).

---

## 13. Local Development
```bash
docker-compose up --build
```
- Dashboard: `http://localhost`
- Swagger docs: `http://localhost:8000/docs`
- To test LIVE Gemini locally: either set `GEMINI_API_KEY` in a `.env` file (simplest), or `gcloud auth application-default login` and set `GCP_PROJECT_ID` (docker-compose auto-mounts your ADC credentials for the latter).

---

## 14. Project Structure
```text
/spectraflow-ai
├── backend/
│   ├── app/
│   │   ├── api/              # incidents, telemetry, rag, intelligence, vision, navigation routers
│   │   ├── agents/           # orchestrator.py — agent personas + predictive models
│   │   ├── services/         # gemini_service (API-key + Vertex AI), rag_service, translation_service, navigation_service
│   │   ├── models/           # Pydantic schemas (enum-constrained, length/bounds validated)
│   │   ├── data/             # db.py (SQLAlchemy/SQLite), stadium_map.py, store.py (live telemetry)
│   │   ├── core/             # config, constants.py (single source of truth for thresholds), security.py, rate_limit.py, cache.py
│   │   └── main.py
│   ├── tests/                 # pytest suite (45 tests) covering every endpoint
│   ├── pytest.ini
│   ├── ruff.toml
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── index.html / style.css / app.js   # WCAG-aligned: ARIA roles, labels, live regions, focus states
│   ├── config.js                 # static default (non-Docker local serving)
│   ├── config.js.template        # regenerated into config.js from BACKEND_API_URL at container start
│   ├── 40-generate-config.sh     # nginx entrypoint hook that does the regeneration
│   ├── Dockerfile / nginx.conf.template
├── cloudbuild.yaml            # GCP CI/CD
├── deploy.sh                  # GCP one-command deploy
├── render.yaml                # Render Blueprint (non-GCP deploy)
├── docker-compose.yml
├── .gitignore
└── README.md
```

---

## 15. 5-Minute Hackathon Pitch: "The Egress Crisis"
- **[0:00–1:00] The Hook**: 80,000 fans exiting MetLife or BC Place — congested gates, 2-hour transit lines, a language barrier separates a family, a fan slips on stairs. Command room operators are drowning in static camera grids. Reactive, fragmented, slow.
- **[1:00–2:00] The Revolution**: SpectraFlow AI is a proactive, unified GenAI stadium brain — analyzing CCTV with Gemini, grounding every recommendation in official SOPs via RAG, and routing dispatch through specialized agents, with a human always in the loop.
- **[2:00–3:15] Live Demo**: trigger a simulated bottleneck → AI drafts a High-severity incident with 3 concrete actions in under 2 seconds → operator clicks Dispatch → the Operational Intelligence tab shows the 30-minute forecast already flagging the next at-risk gate → volunteer chat resolves a Portuguese-speaking fan's question end-to-end.
- **[3:15–4:15] Scalability**: fully serverless on Cloud Run + Vertex AI — near-zero idle cost, scales to tournament-day load, and the identical stack redeploys for concerts, airports, and future tournaments.
- **[4:15–5:00] The Close**: SpectraFlow AI turns stadium chaos into coordinated intelligence — safer, smarter, greener, and inclusive of every fan regardless of language or ability.

---

## 16. Hackathon Judge Q&A Prep

**Q1: How do you handle CCTV data privacy (GDPR/CCPA)?**
We do not run facial recognition or persist PII. Frames are processed in-memory; only anonymized metadata (density scores, movement vectors) persists.

**Q2: What if Gemini hallucinates during a critical incident?**
Human-in-the-Loop approval on every dispatch, plus RAG answers are instructed to refuse rather than invent SOP content when the retrieved excerpt doesn't cover the question — verified in `rag_service.answer_query`'s `ai_grounded` flag.

**Q3: How do you keep video-analysis latency low?**
Edge pre-filtering triggers Gemini only on meaningful frame deltas, and Gemini 2.0 Flash is chosen specifically for low-latency structured JSON responses (~1–2s).

**Q4: Why not always call the LLM — isn't the fallback "cheating"?**
The fallback exists purely for offline demoability and resilience (Cloud Run cold starts, API rate limits). Every fallback response is explicitly flagged (`ai_generated: false` / `ai_grounded: false`) in the API response so the system is never dishonest about its own confidence.

**Q5: How does this scale cost-wise across many stadiums simultaneously?**
Cloud Run scales to zero between events and horizontally per-venue; Gemini Flash is priced for high-throughput structured tasks; BigQuery/Spanner costs scale with actual tournament traffic, not idle capacity.
