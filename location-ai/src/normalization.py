import re
import unicodedata

_REPLACEMENTS = {
    r"\bmile four\b": "mile 4", r"\bmile three\b": "mile 3",
    r"\bmile six\b": "mile 6", r"\bmile two\b": "mile 2",
    r"\bmile five\b": "mile 5", r"\bmile eight\b": "mile 8",
    r"\bm4\b": "mile 4", r"\bm3\b": "mile 3", r"\bm6\b": "mile 6",
    r"\bupstation\b": "up station", r"\bla liga\b": "laliga",
}

_DIRECTION_RE = re.compile(r"\b(near|opposite|beside|behind|in front of|before|after|at|around|below)\b", re.I)

def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "").lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    for pattern, replacement in _REPLACEMENTS.items():
        text = re.sub(pattern, replacement, text)
    return re.sub(r"\s+", " ", text).strip()

def direction(text: str):
    match = _DIRECTION_RE.search(text or "")
    return match.group(1).lower() if match else None
