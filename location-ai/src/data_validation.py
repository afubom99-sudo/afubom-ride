import csv
from pathlib import Path

REQUIRED_LANDMARK_COLUMNS = {"id", "name", "neighborhood", "category", "latitude", "longitude", "description", "verification_status", "source_url", "coordinate_source", "plus_code", "active"}
VALID_STATUSES = {"unverified", "name_verified", "pin_verified"}

def validate_landmarks(path: Path):
    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        missing = REQUIRED_LANDMARK_COLUMNS - set(reader.fieldnames or [])
        if missing:
            return [{"record": "header", "issue": f"missing columns: {sorted(missing)}"}], 0
        rows = list(reader)
    issues = []
    ids = set()
    for index, row in enumerate(rows, 2):
        if row["id"] in ids:
            issues.append({"record": index, "issue": f"duplicate ID: {row['id']}"})
        ids.add(row["id"])
        if not row["name"].strip():
            issues.append({"record": index, "issue": "blank name"})
        if row["verification_status"] not in VALID_STATUSES:
            issues.append({"record": index, "issue": "invalid verification_status"})
        lat, lon = row["latitude"].strip(), row["longitude"].strip()
        if bool(lat) != bool(lon):
            issues.append({"record": index, "issue": "latitude and longitude must be supplied together"})
        if lat and lon:
            try:
                if not (-90 <= float(lat) <= 90 and -180 <= float(lon) <= 180):
                    issues.append({"record": index, "issue": "coordinate outside valid range"})
            except ValueError:
                issues.append({"record": index, "issue": "coordinate is not numeric"})
    return issues, len(rows)
