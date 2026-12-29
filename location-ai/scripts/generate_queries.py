import csv, random
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/"datasets"/"raw"
PROCESSED=ROOT/"datasets"/"processed"
SPLITS=ROOT/"datasets"/"splits"

with (RAW/"landmarks.csv").open(newline="",encoding="utf-8") as f:
    landmarks=list(csv.DictReader(f))

pickup_templates=["I dey for {name}","Come pick me for {name}","Come carry me for {name}","My pickup is at {name}","I dey near {name}","Pick me up at {name}"]
dest_templates=["Take me to {name}","Drop me at {name}","I want go {name}","Go to {name}","Drop me for {name}"]
unknown=["I dey near the hospital","I am near a market","Where is the junction","Take me somewhere","I dey for around here"]

alias_templates={
"Mile 3 Guinness":["Mile Three Guinness","M3 Guinness"],"Mile 4 Nkwen":["Mile Four Nkwen","M4 Nkwen"],
"Foncha Junction":["Foncha Jct"],"Laliga Mile 4":["La Liga Mile 4","Laliga M4"],
"Full Gospel Mission Mile 4":["FGM Mile 4","Full Gospel Mile Four"],"Bamenda Main Market":["Main Market","Big Market"]}

rows=[]; query_id=1
for landmark in landmarks:
    names=[landmark["name"]]+alias_templates.get(landmark["name"],[])
    for name in names:
        for template in pickup_templates:
            rows.append({"query_id":f"Q{query_id:04d}","query":template.format(name=name),"expected_landmark_id":landmark["id"],"pickup_landmark_id":landmark["id"],"destination_landmark_id":"","intent":"pickup","language":"pidgin" if "I dey" in template or "Come" in template else "english","neighborhood":landmark["neighborhood"],"directional_relation":"near" if "near" in template else "at","expected_action":"suggest_landmark","group_id":f"G-{landmark['id']}","example_type":"pickup","synthetic":"true"}); query_id+=1
        for template in dest_templates:
            rows.append({"query_id":f"Q{query_id:04d}","query":template.format(name=name),"expected_landmark_id":landmark["id"],"pickup_landmark_id":"","destination_landmark_id":landmark["id"],"intent":"destination","language":"english","neighborhood":landmark["neighborhood"],"directional_relation":"at","expected_action":"suggest_landmark","group_id":f"G-{landmark['id']}","example_type":"destination","synthetic":"true"}); query_id+=1

for i in range(0,len(landmarks)-1,2):
    start=landmarks[i]; end=landmarks[i+1]
    rows.append({"query_id":f"Q{query_id:04d}","query":f"From {start['name']} to {end['name']}","expected_landmark_id":"","pickup_landmark_id":start["id"],"destination_landmark_id":end["id"],"intent":"route","language":"english","neighborhood":"","directional_relation":"at","expected_action":"suggest_landmark","group_id":f"ROUTE-{i//2}","example_type":"route","synthetic":"true"}); query_id+=1
for i,query in enumerate(unknown):
    rows.append({"query_id":f"Q{query_id:04d}","query":query,"expected_landmark_id":"","pickup_landmark_id":"","destination_landmark_id":"","intent":"unknown","language":"pidgin" if i in (0,4) else "english","neighborhood":"","directional_relation":"near" if i==0 else "","expected_action":"no_match","group_id":f"UNKNOWN-{i}","example_type":"unknown","synthetic":"true"}); query_id+=1

random.seed(11); random.shuffle(rows)
fields=["query_id","query","expected_landmark_id","pickup_landmark_id","destination_landmark_id","intent","language","neighborhood","directional_relation","expected_action","group_id","example_type","synthetic"]
with (PROCESSED/"location_queries.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)

# Deterministic 70/15/15 split by group while preserving duplicates in one split.
groups={};
for row in rows:
    groups.setdefault(row["group_id"],[]).append(row)
group_ids=list(groups)
train_ids=set(group_ids[::10] + group_ids[1::10] + group_ids[2::10] + group_ids[3::10] + group_ids[4::10] + group_ids[5::10] + group_ids[6::10])
for split in ("train","validation","test"):
    (SPLITS/f"{split}.csv").unlink(missing_ok=True)
with (SPLITS/"train.csv").open("w",newline="",encoding="utf-8") as tf, (SPLITS/"validation.csv").open("w",newline="",encoding="utf-8") as vf, (SPLITS/"test.csv").open("w",newline="",encoding="utf-8") as xf:
    tw=csv.DictWriter(tf,fieldnames=fields); vw=csv.DictWriter(vf,fieldnames=fields); xw=csv.DictWriter(xf,fieldnames=fields)
    for w in (tw,vw,xw): w.writeheader()
    for i,group in enumerate(group_ids):
        target=tw if i % 10 < 7 else vw if i % 10 == 7 else xw
        target.writerows(groups[group])
print(f"Generated {len(rows)} synthetic labeled queries")
