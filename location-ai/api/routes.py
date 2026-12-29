from fastapi import APIRouter, HTTPException, Query
from src.repository import LandmarkRepository
from src.search_engine import HybridSearch
from src.intent_detection import detect_intent, language_hint
from src.entity_extraction import extract_mentions
from src.ambiguity import ambiguity_action
from src.schemas import InterpretRequest, FeedbackRequest
from config.settings import DB_PATH, MAX_RESULTS

repository=LandmarkRepository(DB_PATH)
engine=HybridSearch(repository)
router=APIRouter()

@router.get("/health")
def health():
    return {"status":"ok","service":"Afubom Location AI"}

@router.get("/api/landmarks")
def landmarks(limit:int=Query(100,ge=1,le=500),offset:int=Query(0,ge=0)):
    return {"count":len(repository.all_landmarks()),"items":repository.list_landmarks(limit,offset)}

@router.get("/api/landmarks/{landmark_id}")
def landmark(landmark_id:str):
    record=repository.get_landmark(landmark_id)
    if not record:
        raise HTTPException(status_code=404,detail="Landmark not found")
    return record

@router.get("/api/search")
def search(q:str=Query(...,min_length=1,max_length=500),limit:int=Query(5,ge=1,le=MAX_RESULTS)):
    candidates=engine.search(q,limit)
    top=candidates[0]["retrieval_score"] if candidates else 0
    gap=(candidates[0]["retrieval_score"]-candidates[1]["retrieval_score"]) if len(candidates)>1 else top
    action=ambiguity_action(q,candidates,top,gap)
    return {"query":q,"action":action,"candidates":candidates}

@router.post("/api/interpret")
def interpret(payload:InterpretRequest):
    parts=extract_mentions(payload.query)
    intent=detect_intent(payload.query)
    mention=parts["pickup_mention"] or parts["destination_mention"] or parts["landmark_mention"]
    candidates=engine.search(mention,MAX_RESULTS) if mention else []
    top=candidates[0]["retrieval_score"] if candidates else 0
    gap=(candidates[0]["retrieval_score"]-candidates[1]["retrieval_score"]) if len(candidates)>1 else top
    action=ambiguity_action(payload.query,candidates,top,gap)
    return {
        **parts,"intent":intent,"language_hint":language_hint(payload.query),"neighborhood_mention":None,
        "clarification_required":action in {"show_multiple_candidates","ask_for_clarification","no_match"},
        "action":action,"candidates":candidates,
    }

@router.post("/api/feedback")
def feedback(payload:FeedbackRequest):
    if payload.landmark_id:
        if not repository.get_landmark(payload.landmark_id):
            raise HTTPException(status_code=404, detail="Landmark not found")
    repository.record_feedback(payload.query, payload.landmark_id, payload.helpful)
    stats = repository.feedback_stats()
    return {"status":"recorded","learning":"confirmed aliases are promoted immediately","stats":stats}

@router.post("/api/route/interpret")
def route(payload:InterpretRequest):
    parts=extract_mentions(payload.query)
    def resolve(mention):
        if not mention:
            return {"mention":None,"action":"no_match","candidates":[]}
        candidates=engine.search(mention,MAX_RESULTS)
        top=candidates[0]["retrieval_score"] if candidates else 0
        gap=(candidates[0]["retrieval_score"]-candidates[1]["retrieval_score"]) if len(candidates)>1 else top
        return {"mention":mention,"action":ambiguity_action(mention,candidates,top,gap),"candidates":candidates}
    return {"original_query":payload.query,"normalized_query":parts["normalized_query"],"intent":"route","pickup":resolve(parts["pickup_mention"]),"destination":resolve(parts["destination_mention"]),"directional_relation":parts["directional_relation"]}
