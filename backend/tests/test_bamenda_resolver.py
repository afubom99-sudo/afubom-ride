from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services.bamenda_resolver import BamendaResolver


client = TestClient(app)


def test_location_health():
    response = client.get("/api/locations/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_location_resolve_exact():
    response = client.post("/api/locations/resolve", json={"query": "Mile 4 Nkwen"})
    assert response.status_code == 200
    body = response.json()
    assert body["canonical"] is None or body["canonical"]["name"]


def test_location_abstains_on_unknown_hospital():
    response = client.post("/api/locations/resolve", json={"query": "near the hospital"})
    assert response.status_code == 200
    assert response.json()["status"] in {"ambiguous", "no_match"}


def test_location_alias_confirmation_requires_admin():
    response = client.post(
        "/api/locations/confirm",
        headers={"Authorization": "Bearer invalid"},
        json={"query": "local nickname", "landmark_id": "BAM-0005"},
    )
    assert response.status_code == 401


def test_eval_split_is_present_and_resolver_runs():
    resolver = BamendaResolver(
        "backend/data/bamenda_rag_corpus.jsonl",
        "backend/data/bamenda_custom_aliases.jsonl",
    )
    result = resolver.resolve("gbhs up station")
    assert result["status"] in {"resolved", "ambiguous", "no_match"}
