"""
GenAI-powered wayfinding. Given a fan's natural-language destination
request and their current coordinates, this:
  1. Matches the request to the best stadium POI (keyword scoring, with
     Gemini as a disambiguator when the query is ambiguous or the keyword
     match is weak).
  2. Computes a straight-line distance + estimated walk time on the
     simplified stadium grid (stand-in for a real indoor-routing graph).
  3. Asks Gemini to phrase natural, encouraging turn-by-turn directions
     referencing real landmarks (gates, concourse, level changes) --
     this is the "beyond a simple chatbot" navigation UX layer.
Falls back to deterministic directions if Gemini is unavailable.
"""
import math

from app.data.stadium_map import STADIUM_POIS, find_pois_by_query
from app.services import gemini_service

_CATEGORY_LABELS = {
    "GATE": "gate", "SEATING": "seating section", "RESTROOM": "restroom",
    "CONCESSION": "concession stand", "MEDICAL": "medical unit", "TRANSIT": "transit hub",
    "ACCESSIBILITY": "accessible facility", "SERVICES": "service desk",
}


def _distance_and_eta(origin: dict, destination: dict):
    dx = destination["x"] - origin["x"]
    dy = destination["y"] - origin["y"]
    grid_distance = math.sqrt(dx ** 2 + dy ** 2)
    # ~1 grid unit ≈ 4 meters on this simplified concourse map; average walk speed 1.2 m/s
    meters = round(grid_distance * 4)
    eta_minutes = max(1, round(meters / 1.2 / 60))
    level_change = destination.get("level", 1) - origin.get("level", 1)
    return meters, eta_minutes, level_change


def resolve_destination(query: str, origin: dict = None):
    """Returns the best-matching POI dict, or None if nothing matches."""
    matches = find_pois_by_query(query, origin=origin)
    if matches:
        return matches[0]

    # Ambiguous / no keyword hit: ask Gemini to pick the closest POI id from the catalog
    system = (
        "You are a stadium wayfinding assistant. Given a fan's request and a JSON list of available "
        "points of interest (each with an 'id'), respond with ONLY the single best-matching POI id, "
        "nothing else. If nothing reasonably matches, respond with 'NONE'."
    )
    catalog = [{"id": p["id"], "name": p["name"], "category": p["category"]} for p in STADIUM_POIS]
    prompt = f"Fan request: {query}\n\nAvailable POIs: {catalog}"
    ai_id = gemini_service.generate(prompt, system_instruction=system, temperature=0.0, max_output_tokens=30)
    if ai_id:
        ai_id = ai_id.strip().strip('"').strip("'")
        for p in STADIUM_POIS:
            if p["id"] == ai_id:
                return p
    return None


def get_directions(current_x: float, current_y: float, current_level: int, destination_query: str):
    origin = {"x": current_x, "y": current_y, "level": current_level}
    destination = resolve_destination(destination_query, origin=origin)

    if destination is None:
        return {
            "matched": False,
            "message": (
                "I couldn't confidently match that to a location on the stadium map. "
                "Try mentioning a gate letter, section number, or a facility type "
                "(restroom, medical, concession, transit, elevator)."
            ),
        }

    meters, eta_minutes, level_change = _distance_and_eta(origin, destination)
    category_label = _CATEGORY_LABELS.get(destination["category"], "location")

    system = (
        "You are SpectraFlow AI's stadium wayfinding assistant. Write warm, brief (2-3 sentences) "
        "turn-by-turn walking directions for a fan, given their distance, ETA, and any level change. "
        "Reference concourse landmarks naturally. Do not invent facts beyond what's given."
    )
    prompt = (
        f"Fan is heading to: {destination['name']} ({category_label}).\n"
        f"Distance: {meters} meters. Estimated walk time: {eta_minutes} minute(s). "
        f"Level change: {'go up ' + str(level_change) + ' floor(s)' if level_change > 0 else ('go down ' + str(abs(level_change)) + ' floor(s)') if level_change < 0 else 'same level, no floor change'}."
    )
    ai_text = gemini_service.generate(prompt, system_instruction=system, temperature=0.4, max_output_tokens=150)
    ai_generated = bool(ai_text)
    if not ai_text:
        floor_note = (
            f"Head {'up' if level_change > 0 else 'down'} {abs(level_change)} level(s), then " if level_change != 0 else ""
        )
        ai_text = (
            f"{floor_note}proceed toward {destination['name']}. It's about {meters} meters away — "
            f"roughly a {eta_minutes}-minute walk from your current position."
        )

    return {
        "matched": True,
        "destination": destination,
        "distance_meters": meters,
        "eta_minutes": eta_minutes,
        "level_change": level_change,
        "directions_text": ai_text,
        "ai_generated": ai_generated,
    }
