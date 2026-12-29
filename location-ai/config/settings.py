from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "location_ai.db"
LANDMARKS_CSV = ROOT / "datasets" / "processed" / "landmarks_clean.csv"
ALIASES_CSV = ROOT / "datasets" / "processed" / "landmark_aliases_clean.csv"
MIN_ACCEPT_SCORE = 72.0
MIN_SECOND_GAP = 8.0
MAX_RESULTS = 5
