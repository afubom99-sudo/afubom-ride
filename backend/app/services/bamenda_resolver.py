import json
import re
import threading
from pathlib import Path
from typing import Any

try:
    from rapidfuzz import fuzz
except ImportError:
    fuzz = None

try:
    from sentence_transformers import SentenceTransformer
except ImportError:
    SentenceTransformer = None


class BamendaResolver:
    def __init__(
        self,
        corpus_path: str | Path,
        custom_aliases_path: str | Path | None = None,
        model_name: str = "all-MiniLM-L6-v2",
        min_confidence: float = 0.62,
        ambiguity_gap: float = 0.08,
    ):
        self.corpus_path = Path(corpus_path)
        self.custom_aliases_path = Path(custom_aliases_path) if custom_aliases_path else None
        self.model_name = model_name
        self.min_confidence = min_confidence
        self.ambiguity_gap = ambiguity_gap
        self.records = self._load_jsonl(self.corpus_path)
        self.aliases = self._load_aliases()
        self.model = None
        self.embeddings = None
        self.lock = threading.Lock()

    def _load_jsonl(self, path: Path) -> list[dict[str, Any]]:
        if not path.exists():
            return []
        records = []
        with path.open("r", encoding="utf-8") as file:
            for line in file:
                if line.strip():
                    records.append(json.loads(line))
        return records

    def _load_aliases(self) -> dict[str, str]:
        aliases = {}
        if self.custom_aliases_path and self.custom_aliases_path.exists():
            for record in self._load_jsonl(self.custom_aliases_path):
                alias = str(record.get("alias", "")).strip().casefold()
                landmark_id = str(record.get("landmark_id", "")).strip()
                if alias and landmark_id:
                    aliases[alias] = landmark_id
        return aliases

    def _normalize(self, text: str) -> str:
        text = re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()
        replacements = {
            "m2": "mile 2", "m4": "mile 4", "m3": "mile 3", "m6": "mile 6",
            "gbhs": "government bilingual high school",
            "up station": "up station",
        }
        for source, target in replacements.items():
            text = re.sub(rf"\b{re.escape(source)}\b", target, text)
        return re.sub(r"\s+", " ", text).strip()

    def _ensure_embeddings(self):
        if self.model is not None:
            return
        if SentenceTransformer is None:
            return
        with self.lock:
            if self.model is not None:
                return
            try:
                self.model = SentenceTransformer(self.model_name)
                texts = [str(record.get("text") or record.get("name", "")) for record in self.records]
                self.embeddings = self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
            except Exception:
                self.model = None
                self.embeddings = None

    def _semantic_scores(self, query: str) -> list[float]:
        self._ensure_embeddings()
        if self.model is None or self.embeddings is None:
            return [0.0] * len(self.records)
        try:
            import numpy as np
            vector = self.model.encode([query], normalize_embeddings=True, show_progress_bar=False)[0]
            scores = np.dot(self.embeddings, vector)
            return [float(score) for score in scores]
        except Exception:
            return [0.0] * len(self.records)

    def resolve(self, query: str, limit: int = 5) -> dict[str, Any]:
        normalized = self._normalize(query)
        if not normalized:
            return {
                "status": "ambiguous",
                "canonical": None,
                "confidence": 0.0,
                "alternatives": [],
                "needs_pin_confirmation": True,
            }

        semantic_scores = self._semantic_scores(normalized)
        candidates = []
        exact_alias_id = self.aliases.get(normalized)

        for index, record in enumerate(self.records):
            name = str(record.get("name", ""))
            name_normalized = self._normalize(name)
            exact_name = normalized == name_normalized

            if exact_alias_id == record["id"]:
                exact_alias = True
            else:
                exact_alias = False

            if fuzz:
                rapid = max(
                    fuzz.ratio(normalized, name_normalized) / 100.0,
                    fuzz.token_set_ratio(normalized, name_normalized) / 100.0,
                )
            else:
                rapid = 1.0 if normalized == name_normalized else 0.0

            semantic = float(semantic_scores[index]) if index < len(semantic_scores) else 0.0
            if exact_name:
                confidence = 1.0
                match_type = "exact_name"
            elif exact_alias:
                confidence = 0.98
                match_type = "confirmed_alias"
            else:
                confidence = min(1.0, (0.72 * rapid) + (0.28 * max(0.0, semantic)))
                match_type = "semantic_fuzzy" if semantic >= rapid else "fuzzy"

            candidates.append({
                "id": record["id"],
                "name": name,
                "quarter": record.get("quarter"),
                "subdivision": record.get("subdivision"),
                "category": record.get("category"),
                "sub_category": record.get("sub_category"),
                "latitude": record.get("latitude"),
                "longitude": record.get("longitude"),
                "confidence": round(confidence, 4),
                "match_type": match_type,
            })

        candidates.sort(key=lambda item: (-item["confidence"], item["name"]))
        top = candidates[:limit]
        if not top:
            status = "no_match"
        elif top[0]["confidence"] < self.min_confidence:
            status = "ambiguous"
        elif len(top) > 1 and top[0]["confidence"] - top[1]["confidence"] < self.ambiguity_gap:
            status = "ambiguous"
        else:
            status = "resolved"

        canonical = top[0] if status == "resolved" else None
        return {
            "status": status,
            "canonical": canonical,
            "confidence": canonical["confidence"] if canonical else top[0]["confidence"] if top else 0.0,
            "alternatives": top[1:] if canonical else top,
            "needs_pin_confirmation": bool(status != "resolved" or canonical.get("category") in {"public_place", "quarter", "street"}),
            "model": self.model_name if self.model is not None else "rapidfuzz-fallback",
        }

    def merge_custom_alias(self, query: str, landmark_id: str, confirmed: bool = True) -> bool:
        if not confirmed or not self.custom_aliases_path:
            return False
        if not any(record["id"] == landmark_id for record in self.records):
            return False
        alias = self._normalize(query)
        if not alias:
            return False

        records = self._load_jsonl(self.custom_aliases_path)
        if any(str(record.get("alias", "")).casefold() == alias and record.get("landmark_id") == landmark_id for record in records):
            self.aliases[alias] = landmark_id
            return True

        records.append({"alias": alias, "landmark_id": landmark_id, "confirmed": True})
        self.custom_aliases_path.parent.mkdir(parents=True, exist_ok=True)
        with self.custom_aliases_path.open("w", encoding="utf-8") as file:
            for record in records:
                file.write(json.dumps(record, ensure_ascii=False) + "\n")
        self.aliases[alias] = landmark_id
        return True

    def health(self) -> dict[str, Any]:
        self._ensure_embeddings()
        return {
            "status": "ok",
            "corpus_records": len(self.records),
            "custom_aliases": len(self.aliases),
            "embedding_model": self.model_name if self.model is not None else None,
            "retrieval_mode": "sentence-transformers+rapidfuzz" if self.model is not None else "rapidfuzz-fallback",
        }
