def rank_score(exact=False, alias=False, token=0.0, fuzzy=0.0, neighborhood_match=False):
    score = 0.0
    if exact:
        score += 100.0
    elif alias:
        score += 92.0
    else:
        score += 55.0 * token + 45.0 * fuzzy
    if neighborhood_match:
        score += 5.0
    return round(min(score, 100.0), 2)

def classify_action(top_score, gap):
    if top_score < 72:
        return "no_match"
    if gap < 8:
        return "show_multiple_candidates"
    if top_score >= 92:
        return "suggest_landmark"
    return "ask_for_clarification"
