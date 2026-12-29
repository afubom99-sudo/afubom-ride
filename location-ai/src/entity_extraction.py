import re
from .normalization import normalize, direction

LOCATION_LINKERS = [r"\bfrom\s+(.+?)\s+to\s+(.+)", r"\bpick(?: me)?(?: up)?(?: for| at)?\s+(.+?)\s+(?:and )?drop(?: me)?(?: at| for)?\s+(.+)"]

def extract_mentions(text: str):
    original = text or ""
    normalized = normalize(original)
    pickup = None
    destination = None

    for pattern in LOCATION_LINKERS:
        match = re.search(pattern, normalized)
        if match:
            pickup = match.group(1).strip()
            destination = match.group(2).strip()
            break

    if not pickup:
        intent_pick = re.search(r"(?:come pick me|come carry me|pick me up|pick me|my pickup is|i dey (?:for|near))\s*(.+)", normalized)
        if intent_pick:
            pickup = intent_pick.group(1).strip()
        dest_match = re.search(r"(?:take me to|drop me (?:at|for)|i want go)\s*(.+)", normalized)
        if dest_match:
            destination = dest_match.group(1).strip()

    mention = pickup or destination
    return {
        "original_query": original,
        "normalized_query": normalized,
        "pickup_mention": pickup,
        "destination_mention": destination,
        "landmark_mention": mention,
        "directional_relation": direction(original),
    }
