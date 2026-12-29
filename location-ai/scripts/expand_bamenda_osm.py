import csv
import json
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "datasets" / "raw"
LANDMARKS = RAW / "landmarks.csv"
ALIASES = RAW / "landmark_aliases.csv"
SOURCES = RAW / "sources.csv"

BBOX = "5.8900,10.0800,6.0300,10.2200"
OVERPASS_URL = "https://overpass-api.de/api/interpreter"

CATEGORY_MAP = {
    "place_of_worship": "church",
    "school": "school",
    "college": "school",
    "university": "university",
    "hospital": "hospital",
    "clinic": "hospital",
    "doctors": "hospital",
    "pharmacy": "business",
    "marketplace": "market",
    "bus_station": "transport_park",
    "fuel": "business",
    "bank": "business",
    "atm": "business",
    "police": "public_institution",
    "post_office": "public_institution",
    "townhall": "public_institution",
    "government": "public_institution",
    "library": "public_institution",
    "bar": "business",
    "pub": "business",
    "nightclub": "business",
    "cafe": "business",
    "fast_food": "business",
    "restaurant": "business",
    "hotel": "business",
    "guest_house": "business",
    "shop": "business",
    "office": "business",
}

LANDMARK_FIELDS = ["id", "name", "neighborhood", "category", "latitude", "longitude", "description", "verification_status", "source_url", "coordinate_source", "plus_code", "active"]
ALIAS_FIELDS = ["alias_id", "landmark_id", "alias", "language", "alias_status", "source_url"]
SOURCE_FIELDS = ["source_id", "landmark_id", "source_url", "source_type", "date_checked", "evidence_note", "license_note"]


def read_csv(path, fields):
    with path.open("r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        return list(reader)


def category_for(tags):
    if tags.get("highway"):
        return "road"
    if tags.get("place"):
        return "neighborhood" if tags["place"] in {"suburb", "neighbourhood", "quarter", "village"} else "landmark"
    for key in ("amenity", "building", "office", "tourism", "shop", "office"):
        value = tags.get(key)
        if value:
            if key in {"amenity", "office", "tourism", "shop"}:
                if value in CATEGORY_MAP:
                    return CATEGORY_MAP[value]
            if key == "building" and value in {"school", "hospital", "church"}:
                return CATEGORY_MAP.get(value, "landmark")
    if tags.get("aeroway"):
        return "landmark"
    return "landmark"


def fetch_osm():
    query = f'''[out:json][timeout:180];
(
  nwr["name"]["amenity"]({BBOX});
  nwr["name"]["shop"]({BBOX});
  nwr["name"]["office"]({BBOX});
  nwr["name"]["tourism"]({BBOX});
  nwr["name"]["place"]({BBOX});
  nwr["name"]["highway"~"^(primary|secondary|tertiary|residential|unclassified|service)$"]({BBOX});
  nwr["name"]["place_of_worship"]({BBOX});
);
out center tags;'''
    request = urllib.request.Request(
        OVERPASS_URL,
        data=urllib.parse.urlencode({"data": query}).encode("utf-8"),
        headers={"User-Agent": "Afubom-Location-AI/1.0"},
    )
    with urllib.request.urlopen(request, timeout=210) as response:
        return json.load(response)


def main():
    landmarks = read_csv(LANDMARKS, LANDMARK_FIELDS)
    aliases = read_csv(ALIASES, ALIAS_FIELDS)
    sources = read_csv(SOURCES, SOURCE_FIELDS)

    existing_names = {row["name"].strip().casefold(): row for row in landmarks}
    next_id = max([int(row["id"].split("-")[1]) for row in landmarks], default=0) + 1
    next_alias = max([int(row["alias_id"].split("-")[1]) for row in aliases if row["alias_id"].split("-")[1].isdigit()], default=0) + 1
    next_source = max([int(row["source_id"].split("-")[1]) for row in sources if row["source_id"].split("-")[1].isdigit()], default=0) + 1

    try:
        data = fetch_osm()
    except Exception as exc:
        print(f"OSM unavailable: {exc}")
        print(f"Preserved existing {len(landmarks)} landmarks; no data changed.")
        return

    added = 0
    for element in data.get("elements", []):
        tags = element.get("tags") or {}
        name = (tags.get("name") or "").strip()
        if not name:
            continue
        key = name.casefold()
        if key in existing_names:
            continue

        landmark_id = f"BAM-{next_id:04d}"
        neighborhood = tags.get("addr:suburb") or tags.get("addr:neighbourhood") or tags.get("addr:district") or "Bamenda"
        latitude = element.get("lat") or (element.get("center") or {}).get("lat")
        longitude = element.get("lon") or (element.get("center") or {}).get("lon")
        osm_type = element["type"]
        osm_url = f"https://www.openstreetmap.org/{osm_type}/{element['id']}"

        landmark = {
            "id": landmark_id,
            "name": name,
            "neighborhood": neighborhood,
            "category": category_for(tags),
            "latitude": "" if latitude is None else str(latitude),
            "longitude": "" if longitude is None else str(longitude),
            "description": "Imported from OpenStreetMap; identity and safe pickup point still require local review.",
            "verification_status": "name_verified",
            "source_url": osm_url,
            "coordinate_source": "OpenStreetMap public listing",
            "plus_code": "",
            "active": "1",
        }
        landmarks.append(landmark)
        existing_names[key] = landmark

        sources.append({
            "source_id": f"SRC-{next_source:04d}",
            "landmark_id": landmark_id,
            "source_url": osm_url,
            "source_type": "OpenStreetMap",
            "date_checked": date.today().isoformat(),
            "evidence_note": "Public OpenStreetMap name/tag listing within Bamenda bbox.",
            "license_note": "OpenStreetMap data; see ODbL and attribution requirements.",
        })
        next_source += 1

        alt_name = tags.get("alt_name") or tags.get("official_name")
        if alt_name and alt_name.strip().casefold() != key:
            aliases.append({
                "alias_id": f"AL-{next_alias:04d}",
                "landmark_id": landmark_id,
                "alias": alt_name.strip(),
                "language": "name-tag",
                "alias_status": "source-listed",
                "source_url": osm_url,
            })
            next_alias += 1

        added += 1
        next_id += 1
        time.sleep(0.01)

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

    print(f"Added {added} public OSM records; catalog now has {len(landmarks)} unique records.")


if __name__ == "__main__":
    main()
