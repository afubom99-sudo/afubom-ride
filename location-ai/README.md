# Afubom Location AI

Standalone Bamenda landmark intelligence prototype. It uses deterministic normalization, intent/entity extraction, hybrid RapidFuzz retrieval, SQLite, FastAPI, and a responsive local demo.

## Setup from the afu bike project root

```powershell
cd .\location-ai
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
python -m scripts.prepare_data
python -m scripts.generate_queries
python -m scripts.import_landmarks
python -m pytest
python -m scripts.evaluate
python -m uvicorn main:app --reload
```

## Local URLs

- Demo: http://127.0.0.1:8000/
- API: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/health

## Data safety

Candidate records are unverified. No coordinates or verified pickup points are invented. Search results are reference candidates and must be confirmed by a rider/customer before use in booking.

## Expand the Bamenda catalog from OpenStreetMap

```powershell
python -m scripts.expand_bamenda_osm
python -m scripts.generate_queries
python -m scripts.import_landmarks
python -m scripts.evaluate
```

The expansion script merges public named places around Bamenda by exact name without renumbering existing IDs. Rejected or unconfirmed records are never promoted to pickup pins. OSM coordinates are reference points only.

## Continuous learning

After a search, confirm the correct candidate with **This is it** or report **None match**. Confirmations are stored as customer-confirmed aliases in SQLite and become exact search matches immediately. Rejections are stored for review and do not create or change landmarks automatically.

The `/api/feedback` endpoint accepts:

```json
{"query":"my local spelling","landmark_id":"BAM-0005","helpful":true}
```

Do not collect phone numbers or exact personal location history in feedback. Accuracy should be re-measured with `python -m scripts.evaluate` after confirmed examples are added to reviewed datasets.

## Future upgrades

The baseline is modular for later sentence embeddings, vector retrieval, learned ranking, PostgreSQL/PostGIS, structured extraction, and verified-feedback labels.
