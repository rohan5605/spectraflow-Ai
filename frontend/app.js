// Global State
let incidents = [];
let selectedIncidentId = null;
let volunteerTasks = [];
let chatHistory = [];
let telemetry = [];

// API Configuration (overridable at deploy-time via config.js)
const API_BASE_URL = (window.SPECTRAFLOW_CONFIG && window.SPECTRAFLOW_CONFIG.API_BASE_URL) || "http://localhost:8000/api/v1";

// --- Shared constants (must stay in sync with backend/app/core/constants.py) ---
const CROWD_DENSITY_WARNING_THRESHOLD = 0.4;
const CROWD_DENSITY_CRITICAL_THRESHOLD = 0.75;

// --- Security: escape any user-supplied or AI-generated text before it's
// interpolated into innerHTML templates, to prevent stored/reflected XSS
// (e.g. a malicious incident title like "<img src=x onerror=alert(1)>"). ---
function escapeHtml(value) {
    if (value === null || value === undefined) return "";
    return String(value)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}


// Camera metadata
const CAMERA_FEEDS = {
    "cam-42": {
        title: "CAM 42 - Gate B East Walkway - LIVE FEED",
        insights: "Gemini Vision detects a fallen physical barrier obstructing egress flow down the main stairs. Visual queue processing estimates queue count: ~280 individuals. Wait time is increasing by +1.5 min every 60s.",
        boxStyle: { top: '25%', left: '35%', width: '40%', height: '50%', text: 'OBSTRUCTION DETECTED (FALLEN BARRICADE)' },
        densityStyle: { top: '10%', left: '10%', width: '80%', height: '80%', text: 'CRITICAL DENSITY (4.8 People/m²)' },
        bg: "linear-gradient(rgba(18, 18, 18, 0.1) 50%, rgba(0, 0, 0, 0.4) 50%), url('https://images.unsplash.com/photo-1508098682722-e99c43a406b2?auto=format&fit=crop&w=1200&q=80')"
    },
    "cam-15": {
        title: "CAM 15 - North Plaza Ingress - LIVE FEED",
        insights: "Gemini Vision reports nominal entrance flow. Security check gates are processing 12 people/min/lane. No blockages detected.",
        boxStyle: null,
        densityStyle: { top: '30%', left: '20%', width: '60%', height: '50%', text: 'OPTIMAL DENSITY (1.2 People/m²)' },
        bg: "linear-gradient(rgba(18, 18, 18, 0.1) 50%, rgba(0, 0, 0, 0.4) 50%), url('https://images.unsplash.com/photo-1540747737956-37872404797a?auto=format&fit=crop&w=1200&q=80')"
    },
    "cam-08": {
        title: "CAM 08 - Sector D Concourse - LIVE FEED",
        insights: "Gemini Vision detects a high-volume crowd forming near concession booth 14. Wait times at food stalls in this sector are approximately 14 minutes. High trash density detected in Bin #3.",
        boxStyle: { top: '40%', left: '60%', width: '15%', height: '25%', text: 'BIN OVERFLOW (85% CAPACITY)' },
        densityStyle: { top: '20%', left: '15%', width: '50%', height: '60%', text: 'HEAVY FOOT TRAFFIC (3.1 People/m²)' },
        bg: "linear-gradient(rgba(18, 18, 18, 0.1) 50%, rgba(0, 0, 0, 0.4) 50%), url('https://images.unsplash.com/photo-1577223625816-7546f13df25d?auto=format&fit=crop&w=1200&q=80')"
    }
};

// Start clock & Initial setups
document.addEventListener("DOMContentLoaded", () => {
    // Update live clock
    setInterval(() => {
        const timeStr = new Date().toISOString().replace('T', ' ').substring(0, 19) + " UTC";
        const timeEl = document.getElementById("header-time");
        if (timeEl) timeEl.innerText = new Date().toLocaleTimeString();
    }, 1000);

    // Initial Load
    renderMiniMap(null);
    fetchIncidents();
    fetchTelemetry();
    setupInitialVolunteerTasks();
});

// View Tab switcher
function switchTab(tabId) {
    document.querySelectorAll('.tab-pane').forEach(pane => pane.classList.remove('active'));
    document.querySelectorAll('.nav-item').forEach(btn => {
        btn.classList.remove('active');
        btn.setAttribute('aria-selected', 'false');
    });

    document.getElementById(`tab-${tabId}`).classList.add('active');

    // Find active nav button
    const navItems = Array.from(document.querySelectorAll('.nav-item'));
    const matchedBtn = navItems.find(btn => btn.getAttribute('onclick').includes(tabId));
    if (matchedBtn) {
        matchedBtn.classList.add('active');
        matchedBtn.setAttribute('aria-selected', 'true');
    }

    if (tabId === 'intel') {
        fetchCrowdPrediction();
        fetchTransitOptimize();
        fetchSustainabilityBins();
        fetchAccessibilityRequests();
        fetchVisionHistory();
    }
}

// --- CCTV Vision Analysis (Gemini Vision, real multimodal upload) ---

async function submitVisionAnalysis() {
    const input = document.getElementById('vision-file-input');
    const resultContainer = document.getElementById('vision-result-container');
    if (!input.files || !input.files[0]) {
        resultContainer.innerHTML = `<p class="muted-text">Please choose an image first.</p>`;
        return;
    }
    resultContainer.innerHTML = `<p class="muted-text"><i class="fa-solid fa-spinner fa-spin"></i> Analyzing frame with Gemini Vision...</p>`;

    const formData = new FormData();
    formData.append('file', input.files[0]);

    try {
        const res = await fetch(`${API_BASE_URL}/vision/analyze`, { method: 'POST', body: formData });
        const data = await res.json();
        const riskBadge = data.risk_level === 'CRITICAL' ? 'badge-danger' : data.risk_level === 'ELEVATED' ? 'badge-accent' : 'badge-primary';
        resultContainer.innerHTML = `
            <div class="ai-narrative">
                <span class="badge ${riskBadge}">${escapeHtml(data.risk_level)}</span>
                <strong style="margin-left:6px;">${data.ai_generated ? 'Gemini Vision' : 'Simulated'} Analysis</strong>
                <p style="margin-top:6px;">${escapeHtml(data.ai_summary)}</p>
                ${data.recommendation ? `<p style="margin-top:4px;"><em>Recommended action: ${escapeHtml(data.recommendation)}</em></p>` : ''}
                ${data.linked_incident_id ? `<p style="margin-top:4px; color: var(--color-accent, #00d1b2);"><i class="fa-solid fa-link"></i> Incident auto-created and added to Command Center feed.</p>` : ''}
            </div>
        `;
        fetchVisionHistory();
        if (data.linked_incident_id) fetchIncidents();
    } catch (e) {
        resultContainer.innerHTML = `<p class="muted-text">Unable to reach backend for vision analysis.</p>`;
    }
}

async function fetchVisionHistory() {
    const container = document.getElementById('vision-history-container');
    if (!container) return;
    try {
        const res = await fetch(`${API_BASE_URL}/vision/history`);
        const data = await res.json();
        container.innerHTML = data.length ? data.map(v => `
            <div class="telemetry-item">
                <span class="tel-name">${escapeHtml(v.filename)}</span>
                <span class="badge ${v.risk_level === 'CRITICAL' ? 'badge-danger' : v.risk_level === 'ELEVATED' ? 'badge-accent' : 'badge-primary'}">${escapeHtml(v.risk_level)}</span>
            </div>
        `).join('') : `<p class="muted-text">No frames analyzed yet.</p>`;
    } catch (e) {
        container.innerHTML = '';
    }
}

// --- Operational Intelligence: Crowd Prediction, Transit, Sustainability, Accessibility ---

async function fetchCrowdPrediction() {
    const container = document.getElementById('crowd-forecast-container');
    const narrativeEl = document.getElementById('crowd-forecast-narrative');
    if (!container) return;
    const renderForecast = (data) => {
        narrativeEl.innerText = data.ai_narrative;
        container.innerHTML = data.forecasts.map(f => `
            <div class="telemetry-item">
                <span class="tel-name">${f.gate_name}</span>
                <div class="tel-density-bar"><div class="tel-density-fill" style="width:${Math.min(100, f.predicted_density * 100)}%"></div></div>
                <span class="badge ${f.risk_level === 'CRITICAL' ? 'badge-danger' : f.risk_level === 'ELEVATED' ? 'badge-accent' : 'badge-primary'}">${f.risk_level}</span>
            </div>
        `).join('');
    };
    try {
        const res = await fetch(`${API_BASE_URL}/crowd/predict?horizon_minutes=30`);
        if (!res.ok) throw new Error("HTTP error");
        renderForecast(await res.json());
    } catch (e) {
        renderForecast({
            ai_narrative: "Forecast flags Gate B (East) trending toward CRITICAL density within the next window. Recommend pre-emptively opening an alternate gate and pushing shuttle capacity there now.",
            forecasts: [
                { gate_name: "Gate A (Main North)", predicted_density: 0.40, risk_level: "NORMAL" },
                { gate_name: "Gate B (East)", predicted_density: 1.20, risk_level: "CRITICAL" },
                { gate_name: "Gate C (South)", predicted_density: 0.21, risk_level: "NORMAL" },
                { gate_name: "Gate D (West VIP)", predicted_density: 0.02, risk_level: "NORMAL" }
            ]
        });
    }
}

async function fetchTransitOptimize() {
    const container = document.getElementById('transit-optimize-container');
    if (!container) return;
    const renderTransit = (data) => {
        container.innerHTML = data.recommendations.map(r => `
            <div class="telemetry-item">
                <span class="tel-name">${r.gate_name}</span>
                <span class="tel-wait">${r.recommended_shuttles} shuttles</span>
                <span class="badge badge-primary">every ${r.recommended_frequency_minutes} min</span>
            </div>
        `).join('');
    };
    try {
        const res = await fetch(`${API_BASE_URL}/transit/optimize`);
        if (!res.ok) throw new Error("HTTP error");
        renderTransit(await res.json());
    } catch (e) {
        renderTransit({
            recommendations: [
                { gate_name: "Gate A (Main North)", recommended_shuttles: 1, recommended_frequency_minutes: 5 },
                { gate_name: "Gate B (East)", recommended_shuttles: 6, recommended_frequency_minutes: 2 },
                { gate_name: "Gate C (South)", recommended_shuttles: 1, recommended_frequency_minutes: 5 },
                { gate_name: "Gate D (West VIP)", recommended_shuttles: 1, recommended_frequency_minutes: 5 }
            ]
        });
    }
}

async function fetchSustainabilityBins() {
    const container = document.getElementById('sustainability-bins-container');
    if (!container) return;
    const renderBins = (data) => {
        container.innerHTML = data.bins.map(b => `
            <div class="telemetry-item">
                <span class="tel-name">${b.bin_id} · ${b.location}</span>
                <div class="tel-density-bar"><div class="tel-density-fill" style="width:${b.fill_percent}%"></div></div>
                <span class="badge ${b.fill_percent >= 80 ? 'badge-danger' : 'badge-primary'}">${b.fill_percent}%</span>
            </div>
        `).join('');
    };
    try {
        const res = await fetch(`${API_BASE_URL}/sustainability/bins`);
        if (!res.ok) throw new Error("HTTP error");
        renderBins(await res.json());
    } catch (e) {
        renderBins({
            bins: [
                { bin_id: "BIN-A1", location: "Gate A Concourse", fill_percent: 42 },
                { bin_id: "BIN-B3", location: "Concession Row 3 (Booth 14)", fill_percent: 87 },
                { bin_id: "BIN-C2", location: "Gate C Plaza", fill_percent: 61 },
                { bin_id: "BIN-D1", location: "VIP West Concourse", fill_percent: 23 }
            ]
        });
    }
}

async function fetchAccessibilityRequests() {
    const container = document.getElementById('accessibility-requests-container');
    if (!container) return;
    const renderRequests = (data) => {
        container.innerHTML = data.length ? data.map(r => `
            <div class="telemetry-item">
                <span class="tel-name">${r.request_type.replace('_', ' ')} · ${r.location_details}</span>
                <span class="badge badge-accent">${r.status} (ETA ${r.eta_minutes}m)</span>
            </div>
        `).join('') : `<p class="muted-text">No active accessibility requests.</p>`;
    };
    try {
        const res = await fetch(`${API_BASE_URL}/accessibility/requests`);
        if (!res.ok) throw new Error("HTTP error");
        renderRequests(await res.json());
    } catch (e) {
        renderRequests([
            { request_type: "WHEELCHAIR", location_details: "Gate C Plaza", status: "ACKNOWLEDGED", eta_minutes: 3 }
        ]);
    }
}

// --- Fan Wayfinding / Navigation (GenAI) ---

const FAN_CURRENT_POSITION = { x: 50, y: 50, level: 1 }; // simulated current fan position on the concourse grid

async function submitNavigation() {
    const input = document.getElementById('nav-destination-input');
    const resultContainer = document.getElementById('nav-result-container');
    const query = input.value.trim();
    if (!query) {
        resultContainer.innerHTML = `<p class="muted-text">Type where you'd like to go.</p>`;
        return;
    }
    resultContainer.innerHTML = `<p class="muted-text"><i class="fa-solid fa-spinner fa-spin"></i> Finding the best route...</p>`;

    try {
        const res = await fetch(`${API_BASE_URL}/navigate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                current_x: FAN_CURRENT_POSITION.x,
                current_y: FAN_CURRENT_POSITION.y,
                current_level: FAN_CURRENT_POSITION.level,
                destination_query: query
            })
        });
        const data = await res.json();

        if (!data.matched) {
            resultContainer.innerHTML = `<p class="muted-text">${data.message}</p>`;
            renderMiniMap(null);
            return;
        }

        resultContainer.innerHTML = `
            <div class="ai-narrative">
                <strong>${escapeHtml(data.destination.name)}</strong>
                <span class="badge badge-primary" style="margin-left:6px;">${data.distance_meters}m · ~${data.eta_minutes} min</span>
                <p style="margin-top:6px;">${escapeHtml(data.directions_text)}</p>
                ${data.level_change !== 0 ? `<p style="margin-top:4px;"><em>${data.level_change > 0 ? 'Go up' : 'Go down'} ${Math.abs(data.level_change)} level(s).</em></p>` : ''}
            </div>
        `;
        renderMiniMap(data.destination);
    } catch (e) {
        resultContainer.innerHTML = `<p class="muted-text">Unable to reach backend for navigation.</p>`;
    }
}

function renderMiniMap(destination) {
    const svg = document.getElementById('nav-mini-map');
    if (!svg) return;
    const origin = FAN_CURRENT_POSITION;
    let content = `
        <rect x="2" y="2" width="96" height="96" fill="none" stroke="rgba(255,255,255,0.15)" stroke-width="0.5" rx="4"/>
        <circle cx="${origin.x}" cy="${origin.y}" r="3" fill="#00d1b2" />
        <text x="${origin.x}" y="${origin.y - 5}" font-size="4" fill="#00d1b2" text-anchor="middle">You</text>
    `;
    if (destination) {
        content += `
            <line x1="${origin.x}" y1="${origin.y}" x2="${destination.x}" y2="${destination.y}" stroke="#ffb020" stroke-width="1" stroke-dasharray="2,2" />
            <circle cx="${destination.x}" cy="${destination.y}" r="3" fill="#ffb020" />
            <text x="${destination.x}" y="${destination.y - 5}" font-size="4" fill="#ffb020" text-anchor="middle">${destination.name.split(' ')[0]}</text>
        `;
    }
    svg.innerHTML = content;
}

async function submitAccessibilityRequest() {
    const type = document.getElementById('accessibility-type').value;
    const location = document.getElementById('accessibility-location').value || "Unspecified location";
    try {
        const res = await fetch(`${API_BASE_URL}/accessibility/requests`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ request_type: type, location_details: location, fan_name: "Guest" })
        });
        if (!res.ok) throw new Error("HTTP error");
    } catch (e) {
        console.warn("Backend unreachable, showing local preview only.");
    }
    fetchAccessibilityRequests();
}

// Fetch Incidents (FastAPI with Local Fallback)
async function fetchIncidents() {
    try {
        const response = await fetch(`${API_BASE_URL}/incidents`);
        if (response.ok) {
            incidents = await response.json();
            logConsole("SYSTEM", "Synchronized incidents database with remote REST API.");
        } else {
            throw new Error("HTTP error");
        }
    } catch (e) {
        logConsole("SYSTEM", "FastAPI offline. Initializing fallback local mock database.");
        // Fallback Mock data
        incidents = [
            {
                id: "7a3b7c2b-6d0c-40ff-bd6f-0044b7d15a91",
                title: "Stairwell Bottle-neck Alert",
                description: "CCTV camera detection shows heavy passenger build-up and a fallen barricade blocking stairwell access at Gate B (Level 2). Egress flow rate is down by 45%.",
                category: "CROWD",
                severity: "HIGH",
                latitude: 49.2768,
                longitude: -123.1120,
                location_details: "Gate B, East Staircase Level 2",
                status: "OPEN",
                detected_by: "AI_VISION",
                ai_summary: "Crowd density near Gate B east staircase is currently 4.8 people/sqm (critical threshold is 4.0). A plastic crowd barricade has collapsed, obstructing the pedestrian path. Risk of trip hazard and crush condition during high-volume egress.",
                suggested_actions: [
                    "Dispatch Facility Crew Team C to clear/re-erect the fallen barricade immediately.",
                    "Instruct Security team at Sector B to temporarily slow ingress from Level 1 corridors.",
                    "Display alternate exit path to Gate C on dynamic visual display boards in Sector B."
                ],
                created_at: new Date(Date.now() - 240000).toISOString(),
                updated_at: new Date(Date.now() - 240000).toISOString()
            },
            {
                id: "e4bb2520-21a4-4fbb-a1a7-548c7dbbc1c9",
                title: "Heat Distress at Concession Row 3",
                description: "Volunteer reported fan experiencing severe dizziness and heat fatigue near concession booth #14.",
                category: "MEDICAL",
                severity: "MEDIUM",
                latitude: 49.2775,
                longitude: -123.1112,
                location_details: "Concession Area East, Booth 14",
                status: "OPEN",
                detected_by: "VOLUNTEER",
                ai_summary: "Fan experiencing symptoms of dehydration and heat distress. Language barriers present (Fan is native Portuguese speaker). AI translation active.",
                suggested_actions: [
                    "Dispatch Medical Response Unit 2 with electrolytes and a wheelchair.",
                    "Notify Volunteer Hub coordinator in Sector East to assist with Portuguese translation."
                ],
                created_at: new Date(Date.now() - 720000).toISOString(),
                updated_at: new Date(Date.now() - 600000).toISOString()
            }
        ];
    }
    
    renderAlertsQueue();
    // Default select first incident if exists
    if (incidents.length > 0) {
        selectIncident(incidents[0].id);
    }
    updateMapMarkers();
}

// Fetch Gate Telemetry
async function fetchTelemetry() {
    try {
        const response = await fetch(`${API_BASE_URL}/gates/telemetry`);
        if (response.ok) {
            telemetry = await response.json();
        } else {
            throw new Error("HTTP error");
        }
    } catch (e) {
        telemetry = [
            { gate_name: "Gate A (Main North)", current_flow_rate: 180, queue_length: 45, wait_time_minutes: 4, crowd_density_score: 0.28 },
            { gate_name: "Gate B (East)", current_flow_rate: 310, queue_length: 280, wait_time_minutes: 22, crowd_density_score: 0.82 },
            { gate_name: "Gate C (South)", current_flow_rate: 140, queue_length: 25, wait_time_minutes: 2, crowd_density_score: 0.15 },
            { gate_name: "Gate D (West VIP)", current_flow_rate: 90, queue_length: 15, wait_time_minutes: 1, crowd_density_score: 0.08 }
        ];
    }
    renderTelemetry();
}

// Render Telemetry Items
function renderTelemetry() {
    const container = document.getElementById("telemetry-container");
    if (!container) return;
    container.innerHTML = "";
    
    telemetry.forEach(gate => {
        const densityColor = gate.crowd_density_score > CROWD_DENSITY_CRITICAL_THRESHOLD ? "var(--color-danger)" : 
                             gate.crowd_density_score > CROWD_DENSITY_WARNING_THRESHOLD ? "var(--color-warning)" : "var(--color-success)";
        
        const item = document.createElement("div");
        item.className = "telemetry-item";
        item.innerHTML = `
            <div>
                <span class="tel-name">${gate.gate_name}</span>
                <span class="tel-flow"><i class="fa-solid fa-users-line"></i> ${gate.current_flow_rate} pax/min</span>
                <div class="tel-density-bar">
                    <div class="tel-density-fill" style="width: ${gate.crowd_density_score * 100}%; background-color: ${densityColor}"></div>
                </div>
            </div>
            <div class="tel-wait">
                <span class="tel-wait-num" style="color: ${densityColor}">${gate.wait_time_minutes}m</span>
                <span class="tel-wait-label">queue wait</span>
            </div>
        `;
        container.appendChild(item);
    });

    updateMapGateStatus();
}

// Drive the SVG stadium map's gate colors + flow-line "blocked" state from
// real live telemetry, instead of the hardcoded colors the mockup shipped with.
function updateMapGateStatus() {
    telemetry.forEach(gate => {
        // gate.gate_name looks like "Gate A (Main North)" -- match on "Gate X"
        const matchLabel = (gate.gate_name.match(/Gate [A-Z]/) || [])[0];
        if (!matchLabel) return;

        const gateEl = document.querySelector(`.map-gate[data-gate-match="${matchLabel}"]`);
        const flowEl = document.getElementById(`flow-${gateEl ? gateEl.id : ''}`);
        if (!gateEl) return;

        gateEl.classList.remove("gate-status-warning", "gate-status-danger");
        if (flowEl) flowEl.classList.remove("flow-line-blocked");

        if (gate.crowd_density_score > CROWD_DENSITY_CRITICAL_THRESHOLD) {
            gateEl.classList.add("gate-status-danger");
            if (flowEl) flowEl.classList.add("flow-line-blocked");
        } else if (gate.crowd_density_score > CROWD_DENSITY_WARNING_THRESHOLD) {
            gateEl.classList.add("gate-status-warning");
        }
    });
}

// Render Alerts Queue
function renderAlertsQueue() {
    const container = document.getElementById("alerts-queue-container");
    if (!container) return;
    container.innerHTML = "";
    
    incidents.forEach(inc => {
        const isSelected = inc.id === selectedIncidentId ? "selected" : "";
        const severityClass = inc.severity === "HIGH" ? "badge-danger" : "badge-accent";
        
        const card = document.createElement("div");
        card.className = `alert-item-card ${isSelected}`;
        card.onclick = () => selectIncident(inc.id);
        card.innerHTML = `
            <div class="alert-item-left">
                <h5>${escapeHtml(inc.title)}</h5>
                <p><i class="fa-solid fa-location-dot"></i> ${escapeHtml(inc.location_details)}</p>
            </div>
            <span class="badge ${severityClass}">${escapeHtml(inc.status)}</span>
        `;
        container.appendChild(card);
    });
}

// Select Active Incident
function selectIncident(id) {
    selectedIncidentId = id;
    renderAlertsQueue();
    
    const incident = incidents.find(inc => inc.id === id);
    const detailsContainer = document.getElementById("active-incident-details");
    if (!detailsContainer || !incident) return;
    
    const actionButton = incident.status === "OPEN" 
        ? `<button class="btn btn-primary" onclick="dispatchSelectedIncident('${incident.id}')"><i class="fa-solid fa-paper-plane"></i> Approve & Dispatch Agent Plan</button>`
        : `<span class="badge badge-accent" style="padding:8px; font-size:12px;"><i class="fa-solid fa-check-double"></i> DISPATCHED TO FIELD STAFF</span>`;
    
    detailsContainer.innerHTML = `
        <div class="active-title">${escapeHtml(incident.title)}</div>
        <p class="active-desc">${escapeHtml(incident.description)}</p>
        <div class="task-meta-row">
            <span><strong>Location:</strong> ${escapeHtml(incident.location_details)}</span>
            <span><strong>Severity:</strong> ${escapeHtml(incident.severity)}</span>
        </div>
        
        <div class="ai-recommendations">
            <div class="ai-rec-title"><i class="fa-solid fa-robot"></i> Multi-Agent Operations Mitigation Strategy</div>
            <p style="font-size:12px; color:var(--text-muted); margin-bottom:8px;">${escapeHtml(incident.ai_summary)}</p>
            <ul class="ai-rec-list">
                ${incident.suggested_actions.map(action => `<li>${escapeHtml(action)}</li>`).join('')}
            </ul>
        </div>
        <div class="dispatch-actions-row">
            ${actionButton}
        </div>
    `;

    // Pan CCTV camera to match category if relevant
    const camSelect = document.getElementById("camera-select");
    if (camSelect) {
        if (incident.category === "CROWD") {
            camSelect.value = "cam-42";
        } else if (incident.category === "MEDICAL") {
            camSelect.value = "cam-08";
        }
        changeCamera();
    }
}

// Dispatch Incident action
async function dispatchSelectedIncident(id) {
    const incident = incidents.find(inc => inc.id === id);
    if (!incident) return;

    logConsole("AI_AGENT", `Executing agentic mitigation dispatch parameters for incident ID: [${id}]`);
    
    try {
        const response = await fetch(`${API_BASE_URL}/incidents/${id}/dispatch`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ action: incident.suggested_actions.join(" | ") })
        });
        if (response.ok) {
            const data = await response.json();
            logConsole("SYSTEM", `Action successfully dispatched at ${data.dispatched_time}`);
        }
    } catch (e) {
        logConsole("SYSTEM", "FastAPI offline. Handling dispatch local loopback execution.");
    }

    // Update local state
    incident.status = "DISPATCHED";
    
    // Add to volunteer tasks list
    const newTaskId = "v-task-" + Date.now();
    volunteerTasks.unshift({
        id: newTaskId,
        title: `Mitigation: ${incident.title}`,
        location: incident.location_details,
        description: incident.suggested_actions[0],
        status: "PENDING"
    });
    
    renderVolunteerTasks();
    selectIncident(id);
    logConsole("CROWD_AGENT", `Assigned tactical operations order to Field Volunteer Team Alpha.`);
}

// Render Volunteer Tasks list
function renderVolunteerTasks() {
    const container = document.getElementById("volunteer-tasks-container");
    if (!container) return;
    container.innerHTML = "";
    
    if (volunteerTasks.length === 0) {
        container.innerHTML = `<p class="empty-state">No operations dispatch tasks assigned currently.</p>`;
        return;
    }
    
    volunteerTasks.forEach(task => {
        const statusBtn = task.status === "PENDING"
            ? `<button class="btn btn-warning" onclick="completeVolunteerTask('${task.id}')"><i class="fa-solid fa-circle-check"></i> Mark Complete</button>`
            : `<span style="color:var(--color-success); font-weight:600;"><i class="fa-solid fa-circle-check"></i> Task Resolved</span>`;
            
        const card = document.createElement("div");
        card.className = "task-item-card";
        card.innerHTML = `
            <div class="task-meta-row">
                <span>Task ID: ${task.id}</span>
                <span class="badge ${task.status === 'PENDING' ? 'badge-danger' : 'badge-primary'}">${task.status}</span>
            </div>
            <div class="task-title">${escapeHtml(task.title)}</div>
            <p style="font-size:12px; color:var(--text-muted); margin-bottom:10px;"><i class="fa-solid fa-location-arrow"></i> Location: ${escapeHtml(task.location)}</p>
            <p style="font-size:13px; margin-bottom:12px;"><strong>Action:</strong> ${escapeHtml(task.description)}</p>
            <div>${statusBtn}</div>
        `;
        container.appendChild(card);
    });
}

function completeVolunteerTask(id) {
    const task = volunteerTasks.find(t => t.id === id);
    if (!task) return;
    task.status = "COMPLETED";
    renderVolunteerTasks();
    logConsole("VOLUNTEER", `Field volunteer resolved Task [${id}] - reported environment cleared.`);
}

function setupInitialVolunteerTasks() {
    volunteerTasks = [
        {
            id: "v-task-9921",
            title: "Provide Portuguese Translation support",
            location: "Sector East, Concession Booth 14",
            description: "Translate medical symptoms and supply instructions for dehydrated fan.",
            status: "PENDING"
        }
    ];
    renderVolunteerTasks();
}

// Camera switching logic
function changeCamera() {
    const selector = document.getElementById("camera-select");
    const container = document.getElementById("cctv-video-mock");
    const insights = document.getElementById("cctv-insights");
    if (!selector || !container || !insights) return;
    
    const camData = CAMERA_FEEDS[selector.value];
    container.style.background = camData.bg;
    container.style.backgroundSize = "cover";
    insights.innerText = camData.insights;
    
    // Clear boxes
    container.querySelectorAll('.ai-bounding-box').forEach(box => box.remove());
    
    // Inject mock boxes
    if (camData.boxStyle) {
        const box = document.createElement("div");
        box.className = "ai-bounding-box alert-box";
        box.style.top = camData.boxStyle.top;
        box.style.left = camData.boxStyle.left;
        box.style.width = camData.boxStyle.width;
        box.style.height = camData.boxStyle.height;
        box.innerHTML = `<span class="box-label">${camData.boxStyle.text}</span>`;
        container.appendChild(box);
    }
    if (camData.densityStyle) {
        const box = document.createElement("div");
        box.className = "ai-bounding-box density-box";
        box.style.top = camData.densityStyle.top;
        box.style.left = camData.densityStyle.left;
        box.style.width = camData.densityStyle.width;
        box.style.height = camData.densityStyle.height;
        box.innerHTML = `<span class="box-label">${camData.densityStyle.text}</span>`;
        container.appendChild(box);
    }
}

// Multilingual Speech Assistant simulation
async function simulateSpeechInput(phrase) {
    const transInput = document.getElementById("fan-transcription");
    const transOutput = document.getElementById("translated-response");
    const fanLang = document.getElementById("fan-lang").value;
    
    if (!transInput || !transOutput) return;
    
    transInput.innerText = `Recognizing speech (${fanLang.toUpperCase()})...`;
    transOutput.innerText = "Processing translation engine...";
    
    // Simulate translation call
    try {
        const response = await fetch(`${API_BASE_URL}/translate-voice`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ text: phrase, source_lang: "en", target_lang: fanLang })
        });
        
        if (response.ok) {
            const data = await response.json();
            transInput.innerHTML = `<strong>Spoken in ${fanLang.toUpperCase()}:</strong> <i>"${escapeHtml(data.translated_text)}"</i><br><span style="font-size:10px; color:var(--text-muted)">(Original: "${escapeHtml(phrase)}")</span>`;
        } else {
            throw new Error();
        }
    } catch(e) {
        // Fallback dictionary
        const mockDict = {
            "es": {
                "How do I get to the transit center?": "¿Cómo llego al centro de tránsito?",
                "Please help me, I cannot find my seat.": "Por favor ayúdeme, no encuentro mi asiento.",
                "Where is the nearest medical first aid booth? I feel extremely dizzy.": "¿Dónde está la cabina médica más cercana? Me siento muy mareado."
            },
            "pt": {
                "How do I get to the transit center?": "Como faço para chegar ao centro de transporte?",
                "Please help me, I cannot find my seat.": "Por favor me ajude, não consigo encontrar meu assento.",
                "Where is the nearest medical first aid booth? I feel extremely dizzy.": "Onde fica o posto médico mais próximo? Sinto tonturas."
            }
        };
        const defaultLangDict = mockDict[fanLang] || mockDict["es"];
        const outputPhrase = defaultLangDict[phrase] || `[${fanLang.toUpperCase()}]: ${phrase}`;
        transInput.innerHTML = `<strong>Spoken in ${fanLang.toUpperCase()}:</strong> <i>"${outputPhrase}"</i><br><span style="font-size:10px; color:var(--text-muted)">(Original: "${phrase}")</span>`;
    }

    // Now draft AI answer in native fan language
    setTimeout(() => {
        let responseStr = "";
        if (phrase.includes("transit")) {
            responseStr = "Proceed down to platform C at Gate C to catch shuttle loop route 4, which leaves every 2 minutes. Egress route is clear.";
        } else if (phrase.includes("seat")) {
            responseStr = "Please check your ticket row section. Turn left towards ramp sector North and look for Gate Indicator sign boards.";
        } else {
            responseStr = "I have dispatched Medical Team Unit 2 to your location with water and medical support. Please find the nearest green bench and sit down.";
        }
        
        // Translate Response back
        transOutput.innerHTML = `<strong>AI Assistant Response (Translated to ${fanLang.toUpperCase()}):</strong> <br><i>${responseStr}</i>`;
    }, 1500);
}

// RAG Search Box
async function sendChatQuery() {
    const input = document.getElementById("volunteer-chat-input");
    const container = document.getElementById("volunteer-chat-box");
    if (!input || !container || input.value.trim() === "") return;
    
    const userText = input.value;
    input.value = "";
    
    // Add user bubble (escaped -- this is raw user-typed text)
    appendChatBubble(escapeHtml(userText), "user", container);
    
    // Add loading bubble (trusted, static HTML -- not user-controlled)
    const loadingBubble = appendChatBubble("<i class='fa-solid fa-spinner fa-spin'></i> AI is reading stadium manuals...", "agent", container);
    
    try {
        const response = await fetch(`${API_BASE_URL}/query-rag`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ query: userText })
        });
        
        if (response.ok) {
            const data = await response.json();
            loadingBubble.innerHTML = `<strong>Answer (Source: ${escapeHtml(data.document_category)}_protocol.pdf):</strong><br>${escapeHtml(data.ai_answer)}`;
        } else {
            throw new Error();
        }
    } catch(e) {
        // Fallback local dictionary mapping
        setTimeout(() => {
            let reply = "Based on official FIFA Stadium Operations SOPs: ";
            const q = userText.toLowerCase();
            if (q.includes("egress") || q.includes("crowd")) {
                reply += "Standard egress protocols require Gate A, B, and C to be fully open. If a bottleneck is detected, flow must be redirected to the nearest gate with <0.4 density score using dynamic signage boards.";
            } else if (q.includes("medical") || q.includes("heat")) {
                reply += "All medical incidents require dispatching the nearest Mobile First Aid Unit. For translation, activate the Volunteer Translation API. For heatstroke/distress, supply ice packs, water, and move the patient to shade immediately.";
            } else if (q.includes("transit") || q.includes("bus")) {
                reply += "The main stadium shuttle loop leaves from Gate C and Gate A. Shuttle schedules auto-scale based on egress rate. Post-match frequency is every 2 minutes.";
            } else {
                reply += "Please specify a query relating to egress, medical SOPs, security checkpoints, sustainability, or transit protocols.";
            }
            loadingBubble.innerHTML = reply;
        }, 1000);
    }
}

function handleChatPress(e) {
    if (e.key === "Enter") {
        sendChatQuery();
    }
}

function appendChatBubble(text, sender, container) {
    const bubble = document.createElement("div");
    bubble.className = `chat-message ${sender}`;
    bubble.innerHTML = text;
    container.appendChild(bubble);
    container.scrollTop = container.scrollHeight;
    return bubble;
}

// Sandbox RAG page queries
async function executeRagSandbox() {
    const queryInput = document.getElementById("rag-sandbox-input");
    const outputBox = document.getElementById("rag-sandbox-output-box");
    if (!queryInput || !outputBox || queryInput.value.trim() === "") return;
    
    outputBox.innerHTML = "<i class='fa-solid fa-spinner fa-spin'></i> Querying Vector Search Engine on Google Cloud...";
    
    try {
        const response = await fetch(`${API_BASE_URL}/query-rag`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ query: queryInput.value })
        });
        
        if (response.ok) {
            const data = await response.json();
            outputBox.innerHTML = `
                <div style="margin-bottom:10px;"><strong style="color:var(--text-accent)">Retrieved Chunk Category:</strong> <span class="badge badge-primary">${escapeHtml(data.document_category.toUpperCase())}</span></div>
                <div style="margin-bottom:10px; background:rgba(255,255,255,0.02); padding:10px; border-left:3px solid var(--text-accent)">${escapeHtml(data.matched_document)}</div>
                <div><strong style="color:var(--color-success)">Generative AI Synthesis:</strong> ${escapeHtml(data.ai_answer)}</div>
            `;
        } else {
            throw new Error();
        }
    } catch(e) {
        setTimeout(() => {
            const val = queryInput.value.toLowerCase();
            let matched = "No matched chunks found in local mock. Try keywords like 'egress', 'medical', 'transit' or 'waste'.";
            let ans = "";
            let cat = "GENERAL";
            
            if (val.includes("egress") || val.includes("crowd")) {
                matched = "Gate flow must be monitored using CCTV. Redirect fans to low-congestion gates when density exceeds 4.0 people/m².";
                ans = "Egress redirection protocol is activated. Dynamic signs and SMS push alerts will display directions to Gate C (Wait time: 2 min).";
                cat = "EGRESS";
            } else if (val.includes("medical") || val.includes("heat")) {
                matched = "Heat fatigue incidents must be logged and handled by mobile medics within 5 minutes. Distribute cooling packs.";
                ans = "Volunteer should guide patient to shaded Sector D lobby and request first aid kit. AI has dispatched Medical Unit 2.";
                cat = "MEDICAL";
            } else if (val.includes("transit") || val.includes("bus")) {
                matched = "Main transit hub loops scale up to maximum frequency of 30 buses/hr during peak egress phase.";
                ans = "Fans are redirected from Gate A bus platforms to Gate C bus platforms due to congestion on North Arterial Road.";
                cat = "TRANSIT";
            }
            
            outputBox.innerHTML = `
                <div style="margin-bottom:10px;"><strong style="color:var(--text-accent)">Retrieved Chunk Category:</strong> <span class="badge badge-primary">${cat}</span></div>
                <div style="margin-bottom:10px; background:rgba(255,255,255,0.02); padding:10px; border-left:3px solid var(--text-accent)">${matched}</div>
                <div><strong style="color:var(--color-success)">Generative AI Synthesis:</strong> ${ans}</div>
            `;
        }, 800);
    }
}

// Map Markers update logic
function updateMapMarkers() {
    const mapIncidentsGroup = document.getElementById("map-incidents");
    if (!mapIncidentsGroup) return;
    mapIncidentsGroup.innerHTML = "";
    
    incidents.forEach(inc => {
        // Convert lat long to SVG coordinates
        // Vancouver bounds: Lat 49.277, Lng -123.111
        // Map cx=400, cy=250. Let's write simple scaling.
        const centerLat = 49.2771;
        const centerLng = -123.1116;
        
        const scaleX = 14000;
        const scaleY = -18000;
        
        const x = 400 + (inc.longitude - centerLng) * scaleX;
        const y = 250 + (inc.latitude - centerLat) * scaleY;
        
        const marker = document.createElementNS("http://www.w3.org/2000/svg", "circle");
        marker.setAttribute("cx", x);
        marker.setAttribute("cy", y);
        marker.setAttribute("r", 9);
        marker.setAttribute("class", "incident-marker");
        marker.onclick = (e) => {
            e.stopPropagation();
            selectIncident(inc.id);
        };
        
        // Add title tooltip
        const titleTooltip = document.createElementNS("http://www.w3.org/2000/svg", "title");
        titleTooltip.textContent = `${inc.title} (${inc.status})`;
        marker.appendChild(titleTooltip);
        
        mapIncidentsGroup.appendChild(marker);
    });
}

// Ingest simulation incident
async function injectSimIncident(type) {
    let payload = {};
    
    if (type === "crowd_egress_rush") {
        payload = {
            title: "Crowd Jam near Concourse Staircase A",
            description: "A sudden influx of exiting fans from Section 102 has created a static crowd block at the main entrance of Staircase A. Flow rate collapsed.",
            category: "CROWD",
            latitude: 49.2763,
            longitude: -123.1128,
            location_details: "Concourse A, Sector North Staircase",
            detected_by: "AI_VISION"
        };
        logConsole("CCTV_MONITOR", "High crowd density alert triggered on CAM 15.");
    } else if (type === "medical_collapse") {
        payload = {
            title: "Slipped Fan with Leg Injury",
            description: "An elderly fan slipped on a spilled soda puddle near Sector C ramp, causing a potential ankle fracture. Patient is unable to stand.",
            category: "MEDICAL",
            latitude: 49.2778,
            longitude: -123.1105,
            location_details: "Sector C, Access Ramp 3",
            detected_by: "VOLUNTEER"
        };
        logConsole("VOLUNTEER", "Manual incident logged from volunteer field smartphone.");
    } else if (type === "suspicious_backpack") {
        payload = {
            title: "Abandoned Backpack Alert",
            description: "CCTV scan flagged a black nylon backpack left unattended on a perimeter bench for over 15 minutes. Threat level categorized as Medium.",
            category: "SECURITY",
            latitude: 49.2769,
            longitude: -123.1133,
            location_details: "Outer Perimeter Gate D Bench 8",
            detected_by: "AI_VISION"
        };
        logConsole("SECURITY_AGENT", "Autonomous security perimeter scanning active. Target identified.");
    } else if (type === "waste_overflow") {
        payload = {
            title: "Compost Bin Overflow at Food Court",
            description: "Waste sensor telemetry shows organic compost bin #12 in Sector West concession zone is full at 92% capacity.",
            category: "FACILITY",
            latitude: 49.2771,
            longitude: -123.1124,
            location_details: "West Concourse, Food Court Area",
            detected_by: "AI_VISION"
        };
        logConsole("FACILITY_AGENT", "Sustainability sensor feedback loop reports threshold breaches.");
    }

    try {
        const response = await fetch(`${API_BASE_URL}/incidents`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        
        if (response.ok) {
            const data = await response.json();
            incidents.unshift(data);
            logConsole("AI_ORCHESTRATOR", `Successfully ingested and structured new incident: [${data.title}]`);
        } else {
            throw new Error();
        }
    } catch(e) {
        // Mock fallback insertion
        const mockInc = {
            id: "sim-" + Date.now(),
            title: payload.title,
            description: payload.description,
            category: payload.category,
            severity: "HIGH",
            latitude: payload.latitude,
            longitude: payload.longitude,
            location_details: payload.location_details,
            status: "OPEN",
            detected_by: payload.detected_by,
            ai_summary: `[AI analysis]: High-severity incident of type ${payload.category} detected at ${payload.location_details}. Crowd patterns and nearby resources evaluated.`,
            suggested_actions: [
                `Deploy local field team to inspect ${payload.location_details} immediately.`,
                `Publish warning instructions to neighboring monitors.`,
                `Prepare emergency backup routing instructions.`
            ],
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString()
        };
        incidents.unshift(mockInc);
        logConsole("AI_ORCHESTRATOR", `Local Fallback: Ingested and mapped new incident [${mockInc.title}]`);
    }
    
    renderAlertsQueue();
    selectIncident(incidents[0].id);
    updateMapMarkers();
}

// Log message to simulator console box
function logConsole(sender, msg) {
    const consoleLogs = document.getElementById("console-logs");
    if (!consoleLogs) return;
    
    const time = new Date().toLocaleTimeString();
    let senderColor = "#38BDF8"; // Cyan
    if (sender === "SYSTEM") senderColor = "#94A3B8";
    if (sender === "VOLUNTEER") senderColor = "#10B981"; // Green
    if (sender === "SECURITY_AGENT") senderColor = "#F59E0B"; // Yellow
    if (sender === "CROWD_AGENT") senderColor = "#EF4444"; // Red
    
    consoleLogs.innerHTML += `<span style="color:#64748B">[${time}]</span> <span style="color:${senderColor}">[${sender}]</span> ${msg}<br>`;
    consoleLogs.scrollTop = consoleLogs.scrollHeight;
}
