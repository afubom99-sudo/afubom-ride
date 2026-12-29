from pydantic import BaseModel, Field

class InterpretRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)

class SearchResult(BaseModel):
    landmark_id: str
    name: str
    matched_alias: str | None = None
    neighborhood: str | None = None
    category: str
    retrieval_score: float
    verification_status: str
    latitude: float | None = None
    longitude: float | None = None
    match_explanation: str

class FeedbackRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    landmark_id: str | None = None
    helpful: bool

class Interpretation(BaseModel):
    original_query: str
    normalized_query: str
    intent: str
    language_hint: str
    landmark_mention: str | None
    neighborhood_mention: str | None = None
    directional_relation: str | None
    pickup_mention: str | None
    destination_mention: str | None
    clarification_required: bool
    action: str
    candidates: list[SearchResult]
