from .ranking import classify_action

AMBIGUOUS_TERMS = {"hospital", "market", "foncha", "mile 4", "junction", "park", "school", "church"}

def ambiguity_action(query: str, candidates: list[dict], top_score: float, gap: float):
    action = classify_action(top_score, gap)
    words = set(query.lower().replace("the", "").split())
    if words & AMBIGUOUS_TERMS and len(candidates) > 1:
        action = "ask_for_clarification"
    return action
