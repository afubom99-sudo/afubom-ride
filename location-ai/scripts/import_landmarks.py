import csv
from pathlib import Path
from config.settings import ROOT, DB_PATH, LANDMARKS_CSV, ALIASES_CSV
from src.repository import LandmarkRepository


def read_csv(path):
    with path.open(newline="",encoding="utf-8") as f:
        return list(csv.DictReader(f))

if __name__ == "__main__":
    repository=LandmarkRepository(DB_PATH)
    repository.import_landmarks(read_csv(LANDMARKS_CSV), read_csv(ALIASES_CSV))
    print(f"Imported landmarks and aliases into {DB_PATH}")
