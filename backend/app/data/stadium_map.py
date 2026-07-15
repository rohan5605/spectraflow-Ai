"""
Simplified stadium map graph for wayfinding demos. Coordinates are on a
0-100 x/y grid representing the concourse layout (stand-in for a real
BIM/GIS stadium map in production). Each POI has a category so the
navigation service can do fast keyword + Gemini-assisted matching.
"""
import math
import re

STADIUM_POIS = [
    {"id": "gate-a", "name": "Gate A (Main North)", "category": "GATE", "x": 50, "y": 5, "level": 1},
    {"id": "gate-b", "name": "Gate B (East)", "category": "GATE", "x": 92, "y": 45, "level": 2},
    {"id": "gate-c", "name": "Gate C (South)", "category": "GATE", "x": 50, "y": 92, "level": 1},
    {"id": "gate-d", "name": "Gate D (West VIP)", "category": "GATE", "x": 8, "y": 45, "level": 1},
    {"id": "section-101", "name": "Seating Section 101", "category": "SEATING", "x": 35, "y": 25, "level": 1},
    {"id": "section-115", "name": "Seating Section 115", "category": "SEATING", "x": 65, "y": 25, "level": 1},
    {"id": "section-220", "name": "Seating Section 220 (Upper)", "category": "SEATING", "x": 65, "y": 70, "level": 2},
    {"id": "restroom-north", "name": "Restrooms - North Concourse", "category": "RESTROOM", "x": 50, "y": 15, "level": 1},
    {"id": "restroom-east", "name": "Restrooms - East Concourse", "category": "RESTROOM", "x": 85, "y": 50, "level": 1},
    {"id": "restroom-south", "name": "Restrooms - South Concourse", "category": "RESTROOM", "x": 50, "y": 85, "level": 1},
    {"id": "concession-14", "name": "Concession Booth 14 (Concession Row 3)", "category": "CONCESSION", "x": 60, "y": 40, "level": 1},
    {"id": "concession-22", "name": "Concession Booth 22", "category": "CONCESSION", "x": 30, "y": 60, "level": 1},
    {"id": "medical-1", "name": "Mobile First Aid Unit 1", "category": "MEDICAL", "x": 45, "y": 50, "level": 1},
    {"id": "medical-2", "name": "Mobile First Aid Unit 2", "category": "MEDICAL", "x": 65, "y": 50, "level": 1},
    {"id": "transit-hub", "name": "Transit & Shuttle Hub", "category": "TRANSIT", "x": 50, "y": 98, "level": 0},
    {"id": "accessible-elevator-1", "name": "Accessible Elevator - West", "category": "ACCESSIBILITY", "x": 15, "y": 50, "level": 1},
    {"id": "accessible-elevator-2", "name": "Accessible Elevator - East", "category": "ACCESSIBILITY", "x": 85, "y": 50, "level": 1},
    {"id": "lost-found", "name": "Lost & Found Desk", "category": "SERVICES", "x": 50, "y": 50, "level": 1},
]

_CATEGORY_KEYWORDS = {
    "GATE": ["gate", "entrance", "exit"],
    "SEATING": ["seat", "section", "row", "block"],
    "RESTROOM": ["restroom", "bathroom", "toilet", "washroom"],
    "CONCESSION": ["food", "drink", "concession", "snack", "booth", "beer", "water"],
    "MEDICAL": ["medical", "first aid", "doctor", "nurse", "injur", "sick", "dizzy"],
    "TRANSIT": ["transit", "bus", "shuttle", "train", "parking", "taxi", "uber"],
    "ACCESSIBILITY": ["wheelchair", "elevator", "lift", "accessib", "disab"],
    "SERVICES": ["lost", "found", "help desk", "information"],
}

# Generic words that appear in many POI names and shouldn't dominate scoring on their own
_GENERIC_NAME_WORDS = {
    "gate", "seating", "section", "restrooms", "restroom", "concourse", "concession",
    "booth", "mobile", "first", "aid", "unit", "accessible", "elevator", "desk", "row",
}


def _tokenize(text: str):
    return re.findall(r"[a-z0-9]+", text.lower())


def find_pois_by_query(query: str, origin: dict = None):
    """
    Keyword scoring over POI names + categories, with:
      - higher weight for specific/rare tokens (e.g. a gate letter, a section number)
      - lower weight for generic shared words (e.g. "gate", "restroom")
      - distance-based tie-breaking toward `origin` (e.g. "nearest restroom")
    Returns matches sorted best-first.
    """
    q_tokens = set(_tokenize(query))
    scored = []
    for poi in STADIUM_POIS:
        name_tokens = _tokenize(poi["name"])
        matched = [t for t in name_tokens if t in q_tokens]
        name_score = 0
        for t in matched:
            if len(t) == 1 or t.isdigit():
                name_score += 4  # gate letters ("c"), section numbers -> highly specific
            elif t in _GENERIC_NAME_WORDS:
                name_score += 1
            else:
                name_score += 2
        cat_kws = _CATEGORY_KEYWORDS.get(poi["category"], [])
        cat_score = 2 if any(kw in query.lower() for kw in cat_kws) else 0
        total = name_score + cat_score
        if total > 0:
            scored.append((total, poi))

    if not scored:
        return []

    scored.sort(key=lambda t: t[0], reverse=True)
    top_score = scored[0][0]
    top_matches = [p for s, p in scored if s == top_score]

    if len(top_matches) > 1 and origin:
        top_matches.sort(key=lambda p: math.hypot(p["x"] - origin["x"], p["y"] - origin["y"]))

    ranked = top_matches + [p for s, p in scored if s != top_score]
    return ranked
