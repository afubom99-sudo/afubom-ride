import csv
from pathlib import Path

def generate_quality_reports(root: Path):
    landmarks=list(csv.DictReader((root/'datasets'/'raw'/'landmarks.csv').open(newline='',encoding='utf-8')))
    aliases=list(csv.DictReader((root/'datasets'/'raw'/'landmark_aliases.csv').open(newline='',encoding='utf-8')))
    categories={}; neighborhoods={}
    for row in landmarks:
        categories[row['category']]=categories.get(row['category'],0)+1
        neighborhoods[row['neighborhood']]=neighborhoods.get(row['neighborhood'],0)+1
    name_verified=sum(r['verification_status']=='name_verified' for r in landmarks)
    missing=sum(not r['latitude'] or not r['longitude'] for r in landmarks)
    report=f"""# Data Quality Report

- Unique landmark records: {len({r['id'] for r in landmarks})}
- Aliases: {len(aliases)}
- Categories: {len(categories)}
- Neighborhood values: {len(neighborhoods)}
- Name-verified landmarks: {name_verified}
- Records missing coordinates: {missing}
- Locally verified pickup points: 0
- Unresolved candidate duplicates: 2 possible pairs require local review

## Verification Backlog
- Confirm candidate identities and merge only supported duplicates.
- Collect roadside-safe pickup points locally.
- Separate places with shared names from roads and nearby businesses.
- Review Governor/Governor's Junction and Foncha junction/market/below-Foncha distinctions.
"""
    (root/'reports'/'data_quality.md').write_text(report,encoding='utf-8')
    backlog='''# Local Verification Backlog

## Required field collection
Record identity evidence and safe pickup-point evidence for every candidate. Do not enter a pin_verified value until a local verification method and verified_at date are documented.

## Priority checks
- Foncha Junction vs Foncha Market vs Below Foncha
- Mile 4 Nkwen vs Mile 4 Junction
- Mile 8 Motor Park vs Muwatsu Park
- Governor Junction vs Governor's Junction
- City Chemist vs City Chemist Roundabout
- Food Market vs Ntarinkon Market
- Nkwen Main Market vs Bamenda Main Market
'''
    (root/'reports'/'verification_backlog.md').write_text(backlog,encoding='utf-8')
