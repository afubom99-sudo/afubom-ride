import time
from .search_engine import HybridSearch

class ExactBaseline:
    def __init__(self, repository):
        self.repository = repository
    def search(self, query, limit=5):
        normalized = query.lower().strip()
        return [
            {"landmark_id": row["id"]}
            for row in self.repository.all_landmarks()
            if row["name"].lower().strip() == normalized
        ][:limit]

def accuracy(results, expected_ids):
    if not results:
        return 0.0, 0.0, 0.0
    predicted = [row["landmark_id"] if "landmark_id" in row else row.get("id") for row in results]
    top1 = 1.0 if predicted and predicted[0] in expected_ids else 0.0
    top3 = 1.0 if set(predicted[:3]) & set(expected_ids) else 0.0
    reciprocal = 0.0
    for rank, item in enumerate(predicted[:10], 1):
        if item in expected_ids:
            reciprocal = 1.0 / rank
            break
    return top1, top3, reciprocal

def latency_percentile(values, percentile):
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, int(round((percentile / 100.0) * (len(ordered) - 1))))
    return ordered[index]
