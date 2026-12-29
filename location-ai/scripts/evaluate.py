import csv, statistics, time
from pathlib import Path
from config.settings import DB_PATH, ROOT
from src.repository import LandmarkRepository
from src.search_engine import HybridSearch
from src.evaluation import ExactBaseline, accuracy, latency_percentile

TEST=ROOT/"datasets"/"splits"/"test.csv"
REPO=LandmarkRepository(DB_PATH)
ENGINE=HybridSearch(REPO)
BASELINE=ExactBaseline(REPO)

with TEST.open(newline="",encoding="utf-8") as f:
    rows=[row for row in csv.DictReader(f) if row["expected_landmark_id"]]

top1=top3=mrr=0.0; latencies=[]
intent_rows=[]
for row in rows:
    start=time.perf_counter(); results=ENGINE.search(row["query"]); latencies.append((time.perf_counter()-start)*1000)
    a,b,c=accuracy(results,[row["expected_landmark_id"]]); top1+=a; top3+=b; mrr+=c
count=len(rows)
top1/=count or 1; top3/=count or 1; mrr/=count or 1

baseline_top1=0.0
for row in rows:
    baseline_top1+=accuracy(BASELINE.search(row["query"]),[row["expected_landmark_id"]])[0]
baseline_top1/=count or 1

report=f"""# Evaluation Report

## Dataset
- Held-out test rows with a known expected landmark: {count}
- Synthetic data is not evidence of real-world accuracy.

## Hybrid search
- Top-1 accuracy: {top1:.3%}
- Top-3 accuracy: {top3:.3%}
- Mean Reciprocal Rank: {mrr:.3f}
- Exact-only baseline Top-1: {baseline_top1:.3%}

## Latency
- Average: {statistics.mean(latencies):.2f} ms
- 95th percentile: {latency_percentile(latencies,95):.2f} ms

## Limitations
All coordinates and pickup points remain blank. Search outputs are candidate references, not confirmed booking locations. Synthetic performance may not generalize to local speech.
"""
(ROOT/"reports"/"evaluation.md").write_text(report,encoding="utf-8")
print(report)
