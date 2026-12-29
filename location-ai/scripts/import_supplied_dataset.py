import csv
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ATTACHMENT = Path(r"C:\Users\Afubom\Downloads\bamenda_geospatial_dataset.csv")
RAW = ROOT / "datasets" / "raw"
LANDMARKS = RAW / "landmarks.csv"
ALIASES = RAW / "landmark_aliases.csv"
SOURCES = RAW / "sources.csv"

LANDMARK_FIELDS = ["id", "name", "neighborhood", "category", "latitude", "longitude", "description", "verification_status", "source_url", "coordinate_source", "plus_code", "active"]
ALIAS_FIELDS = ["alias_id", "landmark_id", "alias", "language", "alias_status", "source_url"]
SOURCE_FIELDS = ["source_id", "landmark_id", "source_url", "source_type", "date_checked", "evidence_note", "license_note"]


def read_csv(path, fields):
    with path.open("r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if list(reader.fieldnames or []) == []:
            raise ValueError(f"Empty or invalid CSV: {path}")
        file.seek(0)
        return list(csv.DictReader(file))


def category_for(row):
    category = row["category"].strip().lower()
    sub = row["sub_category"].strip().lower()
    if category == "quarter": return "neighborhood"
    if category == "street": return "road"
    if category == "hospital": return "hospital"
    if category == "school": return "school"
    if category == "church": return "church"
    if category == "building":
        if "hospital" in sub: return "hospital"
        if "hotel" in sub or "financial" in sub: return "business"
        return "landmark"
    if category == "public_place":
        if "junction" in sub: return "junction"
        if "transport" in sub: return "transport_park"
        if "market" in sub: return "market"
        return "public_institution"
    return "landmark"


def main():
    if not ATTACHMENT.exists():
        raise FileNotFoundError(f"Attached dataset not found: {ATTACHMENT}")

    supplied = read_csv(ATTACHMENT, [])
    landmarks = read_csv(LANDMARKS, LANDMARK_FIELDS)
    aliases = read_csv(ALIASES, ALIAS_FIELDS)
    sources = read_csv(SOURCES, SOURCE_FIELDS)

    by_name = {row["name"].strip().casefold(): row for row in landmarks}
    next_id = max([int(row["id"].split("-")[1]) for row in landmarks if row["id"].startswith("BAM-")], default=0) + 1
    next_alias = max([int(row["alias_id"].split("-")[1]) for row in aliases if row["alias_id"].startswith("AL-") and row["alias_id"].split("-")[1].isdigit()], default=0) + 1
    next_source = max([int(row["source_id"].split("-")[1]) for row in sources if row["source_id"].startswith("SRC-") and row["source_id"].split("-")[1].isdigit()], default=0) + 1

    updated = 0
    added = 0
    alias_added = 0

    for row in supplied:
        name = row["name"].strip()
        if not name:
            continue
        key = name.casefold()
        landmark = by_name.get(key)

        if landmark:
            landmark["neighborhood"] = row["quarter"].strip() or landmark["neighborhood"]
            landmark["category"] = category_for(row)
            landmark["latitude"] = row["latitude"].strip()
            landmark["longitude"] = row["longitude"].strip()
            landmark["description"] = row["notes"].strip() or landmark["description"]
            if landmark["verification_status"] == "unverified":
                landmark["verification_status"] = "name_verified"
            landmark["source_url"] = "User-supplied bamenda_geospatial_dataset.csv"
            landmark["coordinate_source"] = "Supplied geospatial dataset"
            landmark_id = landmark["id"]
            updated += 1
        else:
            landmark_id = f"BAM-{next_id:04d}"
            landmark = {
                "id": landmark_id,
                "name": name,
                "neighborhood": row["quarter"].strip(),
                "category": category_for(row),
                "latitude": row["latitude"].strip(),
                "longitude": row["longitude"].strip(),
                "description": row["notes"].strip(),
                "verification_status": "name_verified",
                "source_url": "User-supplied bamenda_geospatial_dataset.csv",
                "coordinate_source": "Supplied geospatial dataset",
                "plus_code": "",
                "active": "1",
            }
            landmarks.append(landmark)
            by_name[key] = landmark
            next_id += 1
            added += 1

        source_url = "User-supplied bamenda_geospatial_dataset.csv"
        if not any(source["landmark_id"] == landmark_id and source["source_url"] == source_url for source in sources):
            sources.append({
                "source_id": f"SRC-{next_source:04d}",
                "landmark_id": landmark_id,
                "source_url": source_url,
                "source_type": "User-supplied local dataset",
                "date_checked": date.today().isoformat(),
                "evidence_note": f"Supplied as {row['category']}/{row['sub_category']} in {row['subdivision']}; local identity and pickup point still require review.",
                "license_note": "Dataset supplied by workspace user; verify reuse and redistribution rights.",
            })
            next_source += 1

    with LANDMARKS.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=LANDMARK_FIELDS)
        writer.writeheader()
        writer.writerows(landmarks)

    with ALIASES.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=ALIAS_FIELDS)
        writer.writeheader()
        writer.writerows(aliases)

    with SOURCES.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=SOURCE_FIELDS)
        writer.writeheader()
        writer.writerows(sources)

    processed_landmarks = ROOT / "datasets" / "processed" / "landmarks_clean.csv"
    processed_aliases = ROOT / "datasets" / "processed" / "landmark_aliases_clean.csv"
    processed_landmarks.write_text(LANDMARKS.read_text(encoding="utf-8"), encoding="utf-8")
    processed_aliases.write_text(ALIASES.read_text(encoding="utf-8"), encoding="utf-8")

    print(f"Imported supplied rows: {len(supplied)}")
    print(f"Updated existing records: {updated}")
    print(f"Added new records: {added}")
    print(f"Aliases added by merge: {alias_added}")
    print(f"Catalog total: {len(landmarks)}")
    print("Coordinate status: listing coordinates imported; no pickup point is marked pin_verified")


if __name__ == "__main__":
    main()
