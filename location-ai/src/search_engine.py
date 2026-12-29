from rapidfuzz import fuzz
from .normalization import normalize
from .ranking import rank_score

class HybridSearch:
    def __init__(self, repository):
        self.repository = repository

    def search(self, query: str, limit: int = 5):
        normalized = normalize(query)
        landmarks = self.repository.all_landmarks()
        aliases = self.repository.aliases()
        alias_map = {}
        for alias in aliases:
            alias_map.setdefault(alias["landmark_id"], []).append(alias)

        candidates = []
        for landmark in landmarks:
            canonical = normalize(landmark["name"])
            neighborhood = normalize(landmark.get("neighborhood") or "")
            matched_alias = None
            exact = canonical == normalized
            alias_match = False

            if exact:
                base_alias = None
            else:
                base_alias = None
                for alias in alias_map.get(landmark["id"], []):
                    if normalize(alias["alias"]) == normalized:
                        alias_match = True
                        matched_alias = alias["alias"]
                        break

            token = fuzz.token_set_ratio(normalized, canonical) / 100.0
            fuzzy = fuzz.WRatio(normalized, canonical) / 100.0
            neighborhood_match = bool(neighborhood and neighborhood in normalized)
            score = rank_score(exact=exact, alias=alias_match, token=token, fuzzy=fuzzy, neighborhood_match=neighborhood_match)

            if exact or alias_match or fuzzy >= 0.60:
                explanation = "exact canonical name match" if exact else (
                    f"exact alias match: {matched_alias}" if alias_match else
                    f"fuzzy name match to {landmark['name']}"
                )
                if neighborhood_match:
                    explanation += "; neighborhood context matches"
                candidates.append({
                    "landmark_id": landmark["id"], "name": landmark["name"],
                    "matched_alias": matched_alias, "neighborhood": landmark.get("neighborhood") or None,
                    "category": landmark["category"], "retrieval_score": score,
                    "verification_status": landmark["verification_status"],
                    "latitude": landmark.get("latitude"), "longitude": landmark.get("longitude"),
                    "match_explanation": explanation,
                })

        candidates.sort(key=lambda item: (
            0 if normalize(item["name"]) == normalized else
            1 if item["matched_alias"] and normalize(item["matched_alias"]) == normalized else 2,
            -item["retrieval_score"], item["name"]
        ))
        return candidates[:limit]
