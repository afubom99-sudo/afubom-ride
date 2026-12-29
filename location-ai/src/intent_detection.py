import re

ROUTE_PATTERNS = [r"\bfrom\b.+\bto\b", r"\bpick\s*me.+\bdrop\b", r"\bpick.+\bdrop.+"]
PICKUP_PATTERNS = [r"i dey for", r"i dey near", r"come pick", r"come carry", r"my pickup", r"pick me", r"pick up"]
DEST_PATTERNS = [r"take me", r"drop me", r"i want go", r"destination", r"go to"]

def detect_intent(text: str) -> str:
    normalized = (text or "").lower()
    if any(re.search(pattern, normalized) for pattern in ROUTE_PATTERNS):
        return "route"
    if any(re.search(pattern, normalized) for pattern in PICKUP_PATTERNS):
        return "pickup"
    if any(re.search(pattern, normalized) for pattern in DEST_PATTERNS):
        return "destination"
    return "unknown"

def language_hint(text: str) -> str:
    normalized = (text or "").lower()
    pidgin_markers = ("dey", "mek", "carry", "na", "wey", "for ")
    return "pidgin" if any(marker in normalized.split() for marker in pidgin_markers) else "english"
