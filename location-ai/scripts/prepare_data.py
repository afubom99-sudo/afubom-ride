import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "datasets" / "raw"
PROCESSED = ROOT / "datasets" / "processed"
REPORTS = ROOT / "reports"
TEMPLATES = ROOT / "datasets" / "templates"

CANDIDATES = [
("Center Bold","Nkwen","landmark"),("Mile 3 Guinness","Mile 3","business"),("Foncha Junction","Foncha","junction"),("Laliga Mile 4","Mile 4","landmark"),("City Chemist","Commercial Avenue","business"),("Mile 4 Nkwen","Mile 4","neighborhood"),("Mile 3 Nkwen","Mile 3","neighborhood"),("Mile 6","Mile 6","neighborhood"),("Nkwen Junction","Nkwen","junction"),("Full Gospel Mission Mile 4","Mile 4","church"),
("Mile 2 Junction","Mile 2","junction"),("Mile 4 Junction","Mile 4","junction"),("Mile 5 Junction","Mile 5","junction"),("Finance Junction","Bamenda","junction"),("Ntambesi Junction","Ntambesi","junction"),("Ngeng Junction","Ngeng","junction"),("St Paul Junction","Bamenda","junction"),("Governor Junction","Bamenda","junction"),("Governor's Junction","Bamenda","junction"),("Noble Man Junction","Bamenda","junction"),("Alakuma Junction","Alakuma","junction"),("Council Junction","Bamenda","junction"),("Cow Boy Junction","Bamenda","junction"),("Brasseries Junction","Bamenda","junction"),("Hospital Roundabout","Bamenda","roundabout"),("Pork Meat Junction","Bamenda","junction"),("Rendezvous Junction","Bamenda","junction"),("Nghomgham Junction","Nghomgham","junction"),("Nanga Junction","Nanga","junction"),("Starlight College Junction","Bamenda","junction"),("Customs Junction","Bamenda","junction"),("Nacho Junction","Bamenda","junction"),("Pastoral Junction","Bamenda","junction"),("T-Junction","Bamenda","junction"),("Nkwen Park","Nkwen","transport_park"),("Mbengwi Park","Bamenda","transport_park"),("Bali Motor Park","Bali","transport_park"),("Mile 8 Motor Park","Mile 8","transport_park"),("Muwatsu Park","Mile 8","transport_park"),("Amour Mezam","Bamenda","landmark"),
("Bamenda Main Market","Bamenda","market"),("Mile 4 Market","Mile 4","market"),("Nkwen Main Market","Nkwen","market"),("Foncha Market","Foncha","market"),("Foncha Junction Market","Foncha","market"),("Below Foncha Market","Below Foncha","market"),("Ntarinkon Market","Ntarinkon","market"),("Food Market","Ntarinkon","market"),("Pork Market","Bamenda","market"),("Cattle Market","Bamenda","market"),("Mutangoh Market Square","Mutangoh","market"),("Blue Moon","Bamenda","business"),("Moyo Corner","Bamenda","landmark"),("Hot Spot, Ntenefor","Ntenefor","business"),("Mobile Nkwen","Nkwen","business"),
("Nkwen","Nkwen","neighborhood"),("Foncha","Foncha","neighborhood"),("Below Foncha","Below Foncha","neighborhood"),("Mankon","Mankon","neighborhood"),("Mile 8 Mankon","Mile 8","neighborhood"),("Ntarikon","Ntarikon","neighborhood"),("Ntarinkon","Ntarinkon","neighborhood"),("Up Station","Up Station","neighborhood"),("Commercial Avenue","Commercial Avenue","road"),("Bujong","Bujong","neighborhood"),("Bangshie","Bangshie","neighborhood"),("Ntaghang","Ntaghang","neighborhood"),("Akumbelle","Akumbelle","neighborhood"),("Abangoh","Abangoh","neighborhood"),("Menka","Menka","neighborhood"),("Hausa Quarter","Bamenda","neighborhood"),("Meta Quarter","Bamenda","neighborhood"),("Welcome to Bamenda","Bamenda","landmark"),
("Saint Joseph Metropolitan Cathedral","Bamenda","church"),("Bamenda III Municipal Council","Mankon","public_institution"),("Bamenda Congress Hall","Bamenda","public_institution"),("PMI District Hospital","Bamenda","hospital"),("Bamenda Regional Hospital","Bamenda","hospital"),("St Louis Hospital Nkwen","Nkwen","hospital"),("St John the Baptist Church","Bamenda","church"),("Ringland Medical","Bamenda","hospital"),("Baptist Center Nkwen","Nkwen","church"),("St Francis of Assisi Hospital","Bamenda","hospital"),("GBHS Bayelle-Nkwen","Nkwen","school"),("Nkwen Baptist Church","Nkwen","church"),("GTHS Nkwen","Nkwen","school"),("Baptist Comprehensive High School Nkwen","Nkwen","school"),("Bayelle All Saints Parish","Bayelle","church"),("St Paul's Catholic Church","Bamenda","church"),("Bamenda Grandstand","Bamenda","landmark"),("Starlight College","Bamenda","school"),("Catholic University of Cameroon","Bamenda","university"),
("Angwafo Street","Bamenda","road"),("Awanwu Street","Bamenda","road"),("Azire Street","Azire","road"),("Cantre Street","Bamenda","road"),("Fomukong Street","Bamenda","road"),("Food Market Road","Ntarinkon","road"),("Fundzon Street","Bamenda","road"),("Ghana Street","Bamenda","road"),("Longla Street","Bamenda","road"),("Mafo Street","Bamenda","road"),("Mallam Baba Street","Bamenda","road"),("Mamcho Street","Bamenda","road"),("Mulang Street","Bamenda","road"),("Ndefru Street","Bamenda","road"),("Ngwafang Street","Bamenda","road"),("Takobatam Street","Bamenda","road"),("Tangwani Street","Bamenda","road"),("Treasury Street","Bamenda","road"),("Unification Street","Bamenda","road"),("Vicky Street","Bamenda","road"),("Wum Road","Bamenda","road"),("Foncha Street","Foncha","road")]

ALIASES = {
"Mile 3 Guinness": ["Mile Three Guinness","M3 Guinness"], "Mile 4 Nkwen": ["Mile Four Nkwen","M4 Nkwen"],
"Foncha Junction": ["Foncha Jct"], "Laliga Mile 4": ["La Liga Mile 4","Laliga M4"],
"Full Gospel Mission Mile 4": ["FGM Mile 4","Full Gospel Mile Four"], "Bamenda Main Market": ["Main Market","Big Market"],
"Commercial Avenue": ["Commercial Ave"], "Up Station": ["Upstation"], "Hospital Roundabout": ["Hospital Round About"],
"Governor Junction": ["Governor's Junction"]}

with (RAW / "landmarks.csv").open("w", newline="", encoding="utf-8") as f:
    fields = ["id","name","neighborhood","category","latitude","longitude","description","verification_status","source_url","coordinate_source","plus_code","active"]
    w = csv.DictWriter(f, fieldnames=fields); w.writeheader()
    for i,(name, neighborhood, category) in enumerate(CANDIDATES,1):
        w.writerow({"id":f"BAM-{i:04d}","name":name,"neighborhood":neighborhood,"category":category,"latitude":"","longitude":"","description":"Candidate landmark from supplied Bamenda reference list","verification_status":"unverified","source_url":"","coordinate_source":"","plus_code":"","active":"1"})

name_to_id = {name:f"BAM-{i:04d}" for i,(name,_,_) in enumerate(CANDIDATES,1)}
with (RAW / "landmark_aliases.csv").open("w", newline="", encoding="utf-8") as f:
    fields=["alias_id","landmark_id","alias","language","alias_status","source_url"]
    w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); n=1
    for name, aliases in ALIASES.items():
        for alias in aliases:
            w.writerow({"alias_id":f"AL-{n:04d}","landmark_id":name_to_id[name],"alias":alias,"language":"en","alias_status":"candidate","source_url":""}); n+=1

with (RAW / "sources.csv").open("w", newline="", encoding="utf-8") as f:
    fields=["source_id","landmark_id","source_url","source_type","date_checked","evidence_note","license_note"]
    w=csv.DictWriter(f,fieldnames=fields); w.writeheader()

import shutil
for source_name, target_name in [("landmarks.csv","landmarks_clean.csv"),("landmark_aliases.csv","landmark_aliases_clean.csv")]:
    shutil.copyfile(RAW/source_name, PROCESSED/target_name)

TEMPLATES.mkdir(parents=True, exist_ok=True)
with (TEMPLATES / "local_verification.csv").open("w", newline="", encoding="utf-8") as f:
    fields=["pickup_point_id","landmark_id","label","latitude","longitude","direction","verification_status","verified_at","verification_method"]
    csv.DictWriter(f,fieldnames=fields).writeheader()

print(f"Prepared {len(CANDIDATES)} candidate landmarks")
