import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SOURCE = DATA / "bamenda_geospatial_dataset.csv"


def main():
    DATA.mkdir(parents=True, exist_ok=True)
    corpus_path = DATA / "bamenda_rag_corpus.jsonl"
    eval_path = DATA / "bamenda_ai_alias_eval.jsonl"

    if not SOURCE.exists():
        raise FileNotFoundError(f"Ground-truth CSV missing: {SOURCE}")

    with SOURCE.open("r", newline="", encoding="utf-8") as source:
        rows = list(csv.DictReader(source))

    corpus = []
    eval_rows = []
    for row in rows:
        name = row["name"].strip()
        text = (
            f"{name}. Category: {row['category']}; subcategory: {row['sub_category']}; "
            f"quarter: {row['quarter']}; subdivision: {row['subdivision']}. "
            f"{row['notes']}"
        )
        record = {
            "id": row["id"],
            "name": name,
            "category": row["category"],
            "sub_category": row["sub_category"],
            "quarter": row["quarter"],
            "subdivision": row["subdivision"],
            "latitude": float(row["latitude"]),
            "longitude": float(row["longitude"]),
            "accessibility": row["accessibility"],
            "traffic_level": row["traffic_level"],
            "text": text,
            "source": "bamenda_geospatial_dataset.csv",
            "needs_pin_confirmation": row["category"] in {"public_place", "quarter", "street"},
        }
        corpus.append(record)

        short_name = name.replace("University", "Uni")
        eval_rows.append({
            "query": name,
            "expected_id": row["id"],
            "split": "eval",
            "language": "english",
            "example_type": "exact",
        })
        eval_rows.append({
            "query": short_name,
            "expected_id": row["id"],
            "split": "train",
            "language": "english",
            "example_type": "short_name",
        })

    ambiguous = [
        {"query": "mile 2 park", "expected_id": "pub_005", "split": "eval", "language": "pidgin", "example_type": "ambiguous"},
        {"query": "food market", "expected_id": "pub_012", "split": "eval", "language": "pidgin", "example_type": "ambiguous"},
        {"query": "gbhs up station", "expected_id": "sch_004", "split": "eval", "language": "pidgin", "example_type": "alias"},
        {"query": "near the hospital", "expected_id": None, "split": "eval", "language": "pidgin", "example_type": "abstain"},
    ]
    eval_rows.extend(ambiguous)

    with corpus_path.open("w", encoding="utf-8") as file:
        for record in corpus:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
    with eval_path.open("w", encoding="utf-8") as file:
        for record in eval_rows:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"Ground truth rows: {len(rows)}")
    print(f"RAG corpus: {corpus_path} ({len(corpus)} records)")
    print(f"Alias eval: {eval_path} ({len(eval_rows)} rows)")


if __name__ == "__main__":
    main()
