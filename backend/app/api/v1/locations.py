from pathlib import Path

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from backend.app.api.dependencies import require_roles
from backend.app.models import User, UserRole
from backend.app.services.bamenda_resolver import BamendaResolver


router = APIRouter(prefix="/locations", tags=["Locations"])
DATA_ROOT = Path(__file__).resolve().parents[3] / "data"
resolver = BamendaResolver(
    corpus_path=DATA_ROOT / "bamenda_rag_corpus.jsonl",
    custom_aliases_path=DATA_ROOT / "bamenda_custom_aliases.jsonl",
)


class ResolveLocationRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    limit: int = Field(default=5, ge=1, le=10)


class ConfirmAliasRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    landmark_id: str = Field(..., min_length=1, max_length=100)
    confirmed: bool = True


@router.post("/resolve")
def resolve_location(payload: ResolveLocationRequest):
    return resolver.resolve(payload.query, payload.limit)


@router.get("/health")
def locations_health():
    return resolver.health()


@router.post("/confirm")
def confirm_alias(
    payload: ConfirmAliasRequest,
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
):
    merged = resolver.merge_custom_alias(payload.query, payload.landmark_id, payload.confirmed)
    return {"status": "merged" if merged else "not_merged", "custom_aliases": len(resolver.aliases)}
