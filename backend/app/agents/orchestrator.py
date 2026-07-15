"""
Agent Orchestrator - stands in for the LangGraph multi-agent fleet
(CrowdAgent, MedicalAgent, SecurityAgent, SustainabilityAgent) described in
the architecture. Each category is routed to a specialised system prompt so
Gemini reasons like a domain expert rather than a generic chatbot, and every
output funnels through the same Human-in-the-Loop contract: the agent
DRAFTS, the operator APPROVES (see /incidents/{id}/dispatch).
"""
from app.core.constants import CROWD_DENSITY_CRITICAL_THRESHOLD, CROWD_DENSITY_WARNING_THRESHOLD
from app.services import gemini_service

_PLAYBOOK = {
    "CROWD": ["Alert nearby staff to redirect pedestrian flow.", "Update dynamic digital signage indicators.", "Verify queue rates at adjacent gates."],
    "MEDICAL": ["Dispatch closest Mobile First Aid Unit.", "Clear a transport access route to the location."],
    "SECURITY": ["Alert nearest security patrol via Channel 1.", "Establish a monitoring perimeter via CCTV."],
    "SUSTAINABILITY": ["Dispatch cleaning/waste crew to the location.", "Flag the bin/zone for priority servicing."],
}

_AGENT_NAME = {
    "CROWD": "CrowdAgent",
    "MEDICAL": "MedicalAgent",
    "SECURITY": "SecurityAgent",
    "SUSTAINABILITY": "SustainabilityAgent",
}


def analyze_incident(title: str, description: str, category: str, location_details: str):
    """Returns (ai_summary, suggested_actions, ai_generated: bool)."""
    agent_name = _AGENT_NAME.get(category, "GeneralOpsAgent")
    system = (
        f"You are {agent_name}, a specialised autonomous agent inside SpectraFlow AI, a real-time stadium "
        "operations intelligence system for the FIFA World Cup 2026. Given an incident report, respond with:\n"
        "1) a professional 2-sentence AI situation summary\n"
        "2) a line reading exactly 'ACTIONS:'\n"
        "3) exactly 3 short, concrete, dispatchable action lines, each starting with '-'\n"
        "Do not add any other commentary."
    )
    prompt = f"Category: {category}\nTitle: {title}\nLocation: {location_details}\nDescription: {description}"
    ai_text = gemini_service.generate(prompt, system_instruction=system, temperature=0.5, max_output_tokens=300)

    if ai_text and "ACTIONS:" in ai_text:
        summary_part, actions_part = ai_text.split("ACTIONS:", 1)
        actions = [ln.strip("-• ").strip() for ln in actions_part.strip().splitlines() if ln.strip()]
        if actions:
            return summary_part.strip(), actions[:5], True

    # Deterministic fallback keeps the demo fully functional without cloud credentials
    fallback_summary = (
        f"Simulated {agent_name} analysis for category [{category}]: {description} "
        f"High-confidence trigger detected at {location_details}."
    )
    fallback_actions = _PLAYBOOK.get(category, ["Dispatch general stadium patrol to the location.", "Monitor via CCTV camera loop."])
    return fallback_summary, fallback_actions, False


def predict_crowd(gates: list, horizon_minutes: int = 30):
    """
    Lightweight predictive-analytics model: linear extrapolation of each
    gate's density trend, clipped to [0, 1.2]. In production this is a
    BigQuery ML / Vertex AI Forecasting model trained on historical egress
    telemetry; the interface is identical so swapping it in is a drop-in change.
    """
    steps = horizon_minutes / 5.0
    forecasts = []
    for g in gates:
        projected = g["crowd_density_score"] + g["trend_per_5min"] * steps
        projected = max(0.0, min(1.2, round(projected, 2)))
        risk = (
            "CRITICAL" if projected >= CROWD_DENSITY_CRITICAL_THRESHOLD
            else "ELEVATED" if projected >= CROWD_DENSITY_WARNING_THRESHOLD
            else "NORMAL"
        )
        forecasts.append({
            "gate_name": g["gate_name"],
            "current_density": g["crowd_density_score"],
            "predicted_density": projected,
            "horizon_minutes": horizon_minutes,
            "risk_level": risk,
        })
    return forecasts


def narrate_forecast(forecasts: list) -> str:
    critical = [f for f in forecasts if f["risk_level"] == "CRITICAL"]
    system = (
        "You are SpectraFlow AI's predictive operations narrator. Given a JSON list of gate crowd forecasts, "
        "write ONE short paragraph (max 3 sentences) a command-center operator can scan in 5 seconds, "
        "highlighting the highest-risk gate(s) and one recommended pre-emptive action."
    )
    ai_text = gemini_service.generate(str(forecasts), system_instruction=system, temperature=0.4, max_output_tokens=150)
    if ai_text:
        return ai_text
    if critical:
        names = ", ".join(f["gate_name"] for f in critical)
        return (f"Forecast flags {names} trending toward CRITICAL density within the next window. "
                f"Recommend pre-emptively opening an alternate gate and pushing shuttle capacity there now.")
    return "All gates are trending within normal operating thresholds for the forecast window."


def optimize_transit(gates: list):
    """Rule-based shuttle/bus allocation recommendation derived from live gate telemetry."""
    total_queue = sum(g["queue_length"] for g in gates) or 1
    recs = []
    for g in gates:
        share = g["queue_length"] / total_queue
        shuttles = max(1, round(share * 8))  # assume an 8-shuttle fleet to allocate
        recs.append({
            "gate_name": g["gate_name"],
            "queue_length": g["queue_length"],
            "recommended_shuttles": shuttles,
            "recommended_frequency_minutes": 2 if g["crowd_density_score"] >= 0.6 else 5,
        })
    return recs
