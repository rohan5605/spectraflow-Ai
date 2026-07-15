"""
Simulated *live sensor* data (gate telemetry) and the static SOP knowledge
corpus stay in-memory, since they represent a live feed / reference text,
not transactional records. Incidents, accessibility requests, waste bins,
and vision analyses are now real persisted rows -- see app/data/db.py.
"""

GATE_TELEMETRY = [
    {"gate_name": "Gate A (Main North)", "current_flow_rate": 180, "queue_length": 45, "wait_time_minutes": 4, "crowd_density_score": 0.28, "trend_per_5min": 0.02},
    {"gate_name": "Gate B (East)", "current_flow_rate": 310, "queue_length": 280, "wait_time_minutes": 22, "crowd_density_score": 0.82, "trend_per_5min": 0.09},
    {"gate_name": "Gate C (South)", "current_flow_rate": 140, "queue_length": 25, "wait_time_minutes": 2, "crowd_density_score": 0.15, "trend_per_5min": 0.01},
    {"gate_name": "Gate D (West VIP)", "current_flow_rate": 90, "queue_length": 15, "wait_time_minutes": 1, "crowd_density_score": 0.08, "trend_per_5min": -0.01},
]

STADIUM_SOP_CORPUS = {
    "egress": "Standard egress protocols require Gate A, B, and C to be fully open. If a bottleneck is detected, flow must be redirected to the nearest gate with <0.4 density score using dynamic signage boards and push alerts.",
    "medical": "All medical incidents require dispatching the nearest Mobile First Aid Unit. For translation, activate the Volunteer Translation API. For heatstroke/distress, supply ice packs, water, and move the patient to shade immediately.",
    "security": "For suspicious items, secure a 50-meter perimeter, do not handle the item, and alert Security Commander via Channel 1. For aggressive behavior, security teams should isolate the individuals without initiating physical force unless safety is compromised.",
    "sustainability": "SpectraFlow AI monitors waste bin fills. Bins filled past 80% automatically trigger cleaning crew dispatch to maintain clean facilities and promote organic recycling sorting.",
    "transit": "The main stadium shuttle loop leaves from Gate C and Gate A. Shuttle schedules auto-scale based on egress rate. Post-match frequency is every 2 minutes. If transit grids occur at Gate A, redirect fans to Gate C platform.",
    "accessibility": "Accessibility requests (wheelchair escort, sign language interpretation, sensory-friendly routing) must be acknowledged within 3 minutes. Priority routing avoids stairs and high-density chokepoints, favoring ramps and accessible elevators.",
}
