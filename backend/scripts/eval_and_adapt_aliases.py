import argparse
import json
from pathlib import Path

from backend.app.services.bamenda_resolver import BamendaResolver


ROOT = Path(__file__).resolve().parents[1]
EVAL_PATH = ROOT / "data" / "bamenda_ai_alias_eval.jsonl"
CORPUS_PATH = ROOT / "data" / "bamenda_rag_corpus.jsonl"
CUSTOM_PATH = ROOT / "data" / "bamenda_custom_aliases.jsonl"


def read_jsonl(path: Path):
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def evaluate(resolver: BamendaResolver, split: str) -> dict:
    rows = [row for row in read_jsonl(EVAL_PATH) if row.get("split") == split]
    correct = 0
    abstained = 0
    for row in rows:
        result = resolver.resolve(row["query"])
        expected_id = row.get("expected_id")
        canonical_id = result["canonical"]["id"] if result["canonical"] else None
        if expected_id is None:
            if result["status"] in {"ambiguous", "no_match"}:
                abstained += 1
                correct += 1
        elif canonical_id == expected_id:
            correct += 1
        elif result["status"] in {"ambiguous", "no_match"}:
            abstained += 1

    total = len(rows)
    return {
        "split": split,
        "rows": total,
        "accuracy": round(correct / total, 4) if total else 0.0,
        "abstention_rate": round(abstained / total, 4) if total else 0.0,
    }


def main():
    parser = argparse.ArgumentParser(description="Evaluate and adapt the Bamenda resolver")
    parser.add_argument("--lora", action="store_true", help="Prepare a PEFT/LoRA hook (not run unless 200+ labels exist)")
    parser.add_argument("--min-rows", type=int, default=200)
    args = parser.parse_args()

    resolver = BamendaResolver(CORPUS_PATH, CUSTOM_PATH)
    train = evaluate(resolver, "train")
    val = evaluate(resolver, "eval")
    print(json.dumps({"baseline_train": train, "baseline_eval": val}, indent=2))

    eval_rows = read_jsonl(EVAL_PATH)
    if args.lora:
        if len(eval_rows) < args.min_rows:
            print(json.dumps({
                "lora_status": "not_started",
                "reason": f"Only {len(eval_rows)} labeled rows; minimum is {args.min_rows}",
                "recommended_adapter": "peft + transformers",
            }, indent=2))
        else:
            try:
                import peft  # noqa: F401
                import transformers  # noqa: F401
                print(json.dumps({"lora_status": "dependencies_available", "next_action": "configure a labeled train loop"}, indent=2))
            except ImportError:
                print(json.dumps({"lora_status": "dependencies_missing", "install": "peft transformers accelerate datasets"}, indent=2))


if __name__ == "__main__":
    main()
