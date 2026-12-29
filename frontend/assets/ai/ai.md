# Build Afubom Location AI inside the Afubom Ride project

Act as a senior AI engineer, NLP engineer, data engineer and Python backend developer. Implement a complete, independently runnable Bamenda landmark intelligence system inside my existing Afubom Ride project.

## 1\. Workspace and boundaries

The open VS Code workspace is my existing `afu bike` project.

Create a new folder named `location-ai` directly inside its root:

``` text
afu bike/
├── backend/                 # Existing application; leave untouched
├── ...                      # Other existing files; leave untouched
└── location-ai/             # All new work goes here
```

Inspect the existing directory structure first. Do not assume the example above matches every existing folder.

For this phase:

- Create and modify files only inside `location-ai/`.
- Do not modify the existing backend, frontend, authentication, database, deployment configuration or environment files.
- Do not connect to Neon, Vercel or production APIs.
- Do not deploy, commit or push to GitHub.
- Do not overwrite existing files if `location-ai/` already exists. Inspect them and preserve existing work.
- Build a standalone prototype that can later be integrated into Afubom Ride.
- Use Python 3.11 and Windows PowerShell.
- Use free, lightweight tools. No paid API, credit card, GPU or cloud account should be required.

## 2\. What the system must do

Afubom Ride provides motorcycle rides and deliveries in Bamenda, Cameroon. Customers often describe locations using landmarks, junctions, markets, churches and Cameroon Pidgin rather than formal street addresses.

Build a location intelligence engine that understands queries such as:

- I dey Mile 3 Guinness.
- Come pick me for Center Bold.
- I dey near Laliga Mile 4.
- Take me to Foncha Junction.
- Drop me for City Chemist.
- I dey for M4 near Full Gospel.
- I dey opposite the hospital.
- From Mile 4 to City Chemist.
- Pick me for Foncha and drop me for Nkwen Park.
- I dey below Foncha Market.

The system must extract location mentions, identify pickup and destination intent, retrieve matching landmarks, rank candidates and ask for clarification when necessary.

A landmark is a reference point, not automatically the customer's exact pickup point. Never invent coordinates or silently confirm a booking.

## 3\. Create the project structure

Create complete, working files. Adjust the structure only where necessary and document any changes.

``` text
location-ai/
├── .venv/
├── .gitignore
├── README.md
├── requirements.txt
├── requirements-dev.txt
├── main.py
├── config/
│   ├── __init__.py
│   └── settings.py
├── datasets/
│   ├── raw/
│   │   ├── landmarks.csv
│   │   ├── landmark_aliases.csv
│   │   └── sources.csv
│   ├── processed/
│   │   ├── landmarks_clean.csv
│   │   ├── landmark_aliases_clean.csv
│   │   └── location_queries.csv
│   ├── splits/
│   │   ├── train.csv
│   │   ├── validation.csv
│   │   └── test.csv
│   ├── templates/
│   │   └── local_verification.csv
│   └── data_dictionary.md
├── src/
│   ├── __init__.py
│   ├── normalization.py
│   ├── data_validation.py
│   ├── intent_detection.py
│   ├── entity_extraction.py
│   ├── search_engine.py
│   ├── ranking.py
│   ├── ambiguity.py
│   ├── repository.py
│   ├── schemas.py
│   └── evaluation.py
├── scripts/
│   ├── prepare_data.py
│   ├── import_landmarks.py
│   ├── generate_queries.py
│   └── evaluate.py
├── api/
│   ├── __init__.py
│   └── routes.py
├── static/
│   ├── index.html
│   ├── style.css
│   └── app.js
├── tests/
│   ├── test_normalization.py
│   ├── test_data_validation.py
│   ├── test_intent.py
│   ├── test_extraction.py
│   ├── test_search.py
│   ├── test_ambiguity.py
│   └── test_api.py
├── reports/
│   ├── data_quality.md
│   ├── evaluation.md
│   └── verification_backlog.md
└── docs/
    └── integration_plan.md
```

Create the virtual environment using Python 3.11. Ignore `.venv`, generated SQLite databases, caches and local environment files in Git.

## 4\. Research and populate the landmark dataset

Do not stop at creating empty CSV files or a handful of examples. Populate the dataset with as many distinct, relevant Bamenda landmarks as you can substantiate.

Use the supplied names below as the initial candidate list. Where internet research is available, search public council documents, street directories, OpenStreetMap, transport studies and public place listings. Look for local names used by riders, not only formal business addresses.

Aim for 100 or more distinct records if evidence supports them. Do not invent places to meet a target. If browsing is unavailable, import the supplied candidates as unverified and report the limitation.

### A. User-supplied landmarks — prioritize these

``` text
Center Bold
Mile 3 Guinness
Foncha Junction
Laliga Mile 4
City Chemist
Mile 4 Nkwen
Mile 3 Nkwen
Mile 6
Nkwen Junction
Full Gospel Mission Mile 4
```

Preserve the user's spelling as a candidate name even if online evidence is limited. Investigate alternative spellings separately.

### B. Junctions and transport reference points

``` text
Mile 2 Junction
Mile 4 Junction
Mile 5 Junction
Foncha Junction
Finance Junction
Ntambesi Junction
Ngeng Junction
St Paul Junction
Governor Junction
Governor's Junction
Noble Man Junction
Alakuma Junction
Council Junction
Cow Boy Junction
Brasseries Junction
Hospital Roundabout
Pork Meat Junction
Rendezvous Junction
Nghomgham Junction
Nanga Junction
Starlight College Junction
Customs Junction
Nacho Junction
Pastoral Junction
T-Junction
Nkwen Park
Mbengwi Park
Bali Motor Park
Mile 8 Motor Park
Muwatsu Park
Amour Mezam
```

### C. Markets and commercial landmarks

``` text
Bamenda Main Market
Mile 4 Market
Nkwen Main Market
Foncha Market
Foncha Junction Market
Below Foncha Market
Ntarinkon Market
Food Market
Pork Market
Cattle Market
Mutangoh Market Square
City Chemist
Mile 3 Guinness
Blue Moon
Moyo Corner
Hot Spot, Ntenefor
Mobile Nkwen
```

### D. Neighborhoods and local areas

``` text
Nkwen
Foncha
Below Foncha
Mankon
Mile 8 Mankon
Ntarikon
Ntarinkon
Up Station
Commercial Avenue
Bujong
Bangshie
Ntaghang
Akumbelle
Abangoh
Menka
Hausa Quarter
Meta Quarter
Welcome to Bamenda
```

### E. Churches, hospitals, schools and public institutions

``` text
Full Gospel Mission Mile 4
Saint Joseph Metropolitan Cathedral
Bamenda III Municipal Council
Bamenda Congress Hall
Starlight College
Catholic University of Cameroon
PMI District Hospital
Bamenda Regional Hospital
St Louis Hospital Nkwen
St John the Baptist Church
Ringland Medical
Baptist Center Nkwen
St Francis of Assisi Hospital
GBHS Bayelle-Nkwen
Nkwen Baptist Church
GTHS Nkwen
Baptist Comprehensive High School Nkwen
Bayelle All Saints Parish
St Paul's Catholic Church
Bamenda Grandstand
```

### F. Roads and streets

``` text
Angwafo Street
Awanwu Street
Azire Street
Cantre Street
Commercial Avenue
Fomukong Street
Food Market Road
Fundzon Street
Ghana Street
Longla Street
Mafo Street
Mallam Baba Street
Mamcho Street
Mulang Street
Ndefru Street
Ngwafang Street
Takobatam Street
Tangwani Street
Treasury Street
Unification Street
Vicky Street
Wum Road
Foncha Street
```

These lists contain candidates, possible duplicates and alternative spellings. Investigate before merging. In particular, do not automatically merge:

- Mile 4 Nkwen and Mile 4 Junction.
- Foncha Junction, Foncha Market and Below Foncha.
- Food Market and Ntarinkon Market.
- Governor Junction and Governor's Junction.
- Mile 8 Motor Park and Muwatsu Park.
- City Chemist and City Chemist Roundabout.
- A road, a neighborhood and a business sharing the same name.

If two names refer to the same place, retain one canonical record and store the other as an alias with supporting evidence.

### Research workflow

For each candidate:

1. Search for the exact name plus Bamenda or Cameroon.
2. Check whether the result actually refers to the intended place.
3. Record the source URL, source type and date checked.
4. Record the listed neighborhood and category only when supported.
5. Preserve the source spelling and proposed local spelling.
6. Record any published Plus Code separately, with its source.
7. Leave unknown fields blank.
8. Flag uncertain identity, conflicting locations and possible duplicates for review.
9. Respect source licensing and access conditions. Do not bulk-copy restricted map datasets or assume that public visibility permits commercial reuse.

A source listing can verify a name without verifying a safe roadside pickup point.

## 5\. Design the data model

Use stable IDs such as `BAM-0001`. Do not renumber existing IDs when sorting or cleaning.

### Landmarks

``` csv
id,name,neighborhood,category,latitude,longitude,description,verification_status,source_url,coordinate_source,plus_code,active
```

Categories should distinguish:

``` text
junction
market
transport_park
road
neighborhood
church
hospital
school
university
business
public_institution
roundabout
landmark
unknown
```

Verification statuses:

- `unverified`: candidate name, not independently confirmed.
- `name_verified`: evidence supports the identity of the place.
- `pin_verified`: a specific pickup point has been locally confirmed and documented.

Do not mark a record `pin_verified` merely because a public listing has coordinates.

### Aliases

``` csv
alias_id,landmark_id,alias,language,alias_status,source_url
```

Support multiple aliases per landmark and the same alias belonging to multiple landmarks.

Candidate aliases include:

``` text
Mile 3 Guinness: Mile Three Guinness, M3 Guinness
Mile 4 Nkwen: Mile Four Nkwen, M4 Nkwen
Foncha Junction: Foncha Jct
Laliga Mile 4: La Liga Mile 4, Laliga M4
Full Gospel Mission Mile 4: FGM Mile 4, Full Gospel Mile Four
Bamenda Main Market: Main Market, Big Market
Commercial Avenue: Commercial Ave
Up Station: Upstation
Hospital Roundabout: Hospital Round About
```

Label proposed aliases as candidates. Do not claim that generated spelling variations are established local names.

### Sources

``` csv
source_id,landmark_id,source_url,source_type,date_checked,evidence_note,license_note
```

### Local pickup verification

Create a separate pickup-point table or CSV so that one landmark can have multiple pickup points.

``` csv
pickup_point_id,landmark_id,label,latitude,longitude,direction,verification_status,verified_at,verification_method
```

For example, a junction may have different pickup points on different sides of the road. Do not assume the center of a junction is a safe pickup location.

Never fabricate coordinates. Do not mark a pin verified without the required evidence. Keep customer addresses, phone numbers and personal location histories out of the dataset.

## 6\. Generate labeled query data

Create at least 500 diverse synthetic queries if the catalog supports that number. Aim for broader coverage rather than hundreds of nearly identical sentences.

Include:

- Standard English.
- Cameroon Pidgin.
- Pickup and destination requests.
- Route queries containing both locations.
- Local abbreviations.
- Spelling mistakes.
- Directional expressions.
- Ambiguous names.
- Unknown locations.
- Incomplete queries.
- Neighborhood-only queries.

Use this schema:

``` csv
query_id,query,expected_landmark_id,pickup_landmark_id,destination_landmark_id,intent,language,neighborhood,directional_relation,expected_action,group_id,example_type,synthetic
```

Examples:

``` text
I dey for Mile 3 Guinness.
Come pick me for M3 Guinness.
Take me to Mile Three Guinness.
I dey near Foncha Junction.
Come carry me for Foncha.
Drop me for Laliga M4.
I dey opposite Full Gospel Mile 4.
I want go City Chemist.
I dey for big market.
Pick me up at Center Bold.
I dey near the hospital.
From Mile 4 to City Chemist.
```

Use `null` or an empty ID where the correct outcome is unknown or ambiguous. Do not force a landmark match.

Mark all generated queries as synthetic. Keep human-reviewed examples separate from generated examples.

Split into development, validation and held-out test sets, approximately 70/15/15 where practical. Group related paraphrases and templates to reduce leakage. Document the split method and limitations.

## 7\. Implement normalization and NLP

Create a deterministic, explainable baseline before adding neural models.

Normalize:

``` text
Mile Four → mile 4
M4 → mile 4
Mile Three → mile 3
M3 → mile 3
Mile Six → mile 6
```

Use word boundaries, Unicode normalization, punctuation handling and whitespace cleanup. Preserve meaningful Pidgin and directional words.

Detect intents:

- `pickup`
- `destination`
- `route`
- `unknown`

Recognize expressions such as:

``` text
I dey for
I dey near
Come pick me
Come carry me
My pickup is
Take me to
Drop me at
I want go
From X to Y
```

Extract directional relationships:

``` text
near
opposite
beside
behind
in front of
before
after
at
around
below
```

Do not treat the word “for” alone as sufficient evidence of a pickup intent.

Return structured output with the original query, normalized query, intent, language hint, landmark mention, neighborhood mention, directional relationship, pickup mention, destination mention and clarification requirement.

For route queries, resolve pickup and destination independently. Preserve uncertainty for either side.

## 8\. Implement hybrid search and ranking

Use Python, RapidFuzz and a local SQLite repository.

Implement:

1. Exact canonical-name matching.
2. Exact alias matching.
3. Token-based retrieval.
4. Fuzzy spelling matching.
5. Neighborhood context.
6. Ambiguity detection.
7. Configurable ranking weights.

Return up to five candidates, including:

``` text
landmark_id
name
matched_alias
neighborhood
category
retrieval_score
verification_status
latitude
longitude
match_explanation
```

Use retrieval scores, not invented probability percentages.

Use both the top candidate score and the gap between the first and second candidates. Make thresholds configurable and tune them on validation data.

Possible actions:

``` text
suggest_landmark
show_multiple_candidates
ask_for_clarification
no_match
```

Examples:

- “Take me to Mile 3 Guinness” → suggest the matching landmark and request confirmation.
- “I dey near the hospital” → ask which hospital.
- “I dey for Foncha” → show relevant candidates or ask for a more specific landmark.
- “I dey opposite City Chemist” → identify City Chemist as a reference point, not the exact pickup pin.
- “From Mile 4 to City Chemist” → resolve both ends independently.

Never return an unverified landmark as a confirmed booking location.

## 9\. Build the local FastAPI service

Implement:

``` text
GET  /health
GET  /api/landmarks
GET  /api/landmarks/{landmark_id}
GET  /api/search?q=...
POST /api/interpret
POST /api/route/interpret
```

Validate input length, result limits and missing records. Return clear JSON errors.

Use a repository interface so SQLite can later be replaced with PostgreSQL without rewriting the search engine.

The API must work locally and expose Swagger documentation at `/docs`.

Do not connect to the existing Afubom Ride database.

## 10\. Build the demonstration interface

Create a responsive local web application named **Afubom Location AI**.

Design: royal blue, white and dark navy, with a clean professional interface.

Include:

- Natural-language search input.
- Search button and example queries.
- Ranked results from the actual API.
- Landmark category and neighborhood.
- Retrieval score and match explanation.
- Intent and directional relationship.
- Clarification messages.
- Candidate selection.
- Pickup and destination results for route queries.
- Verification status.
- Developer view showing the actual JSON response.
- Clear indication when a verified pickup pin is unavailable.

Do not hardcode search results. Do not display fake map markers or invent map coordinates.

Serve the interface through FastAPI so it runs with one local command.

## 11\. Data validation and quality reports

Implement a repeatable data preparation pipeline that:

- Validates required columns.
- Checks unique IDs.
- Detects exact and possible duplicates.
- Checks alias references.
- Validates coordinate ranges.
- Requires latitude and longitude together.
- Checks verification status.
- Rejects unsupported `pin_verified` records.
- Preserves raw data.
- Writes cleaned datasets.
- Reports invalid records and unresolved issues.

Generate `reports/data_quality.md` with actual counts of landmarks, aliases, categories, neighborhoods, missing coordinates, verified names, verified pickup points and unresolved duplicates.

Generate `reports/verification_backlog.md` listing the records I should verify locally.

Create a template I can use while collecting local landmark information.

## 12\. Evaluation and testing

Measure:

- Top-1 landmark accuracy.
- Top-3 landmark accuracy.
- Mean Reciprocal Rank.
- Intent classification accuracy.
- Unknown-query rejection.
- Ambiguity detection.
- False confident matches.
- Average and 95th-percentile search latency.

Compare an exact-only baseline against the hybrid engine.

Use the held-out test set only for final evaluation. Report the actual dataset sizes and results. Explain that synthetic performance is not proof of real-world accuracy.

Write automated tests for normalization, aliases, misspellings, Pidgin requests, route extraction, ambiguity, unknown queries, missing coordinates, invalid records, duplicate IDs, API responses and consistent ranking.

Run the tests and fix failures. Never claim a test passed unless it was executed successfully.

## 13\. Prepare future machine-learning upgrades

Keep modules separate so I can later add:

- Sentence Transformers.
- Multilingual semantic embeddings.
- Vector similarity search.
- Learned ranking.
- Structured language-model extraction.
- PostgreSQL and PostGIS.
- Feedback from locally verified search results.

Do not install large neural models in the first version. Document how future models can be compared against the baseline.

Explain accurately that the first version is a hybrid NLP and information-retrieval engine, not a neural network trained from scratch.

## 14\. Integration plan — do not execute yet

Create `docs/integration_plan.md` explaining how this standalone module could later connect to Afubom Ride.

Cover:

1. Moving the landmark catalog into PostgreSQL.
2. Connecting the booking location input to the search endpoint.
3. Showing candidate landmarks.
4. Asking the customer to confirm an exact pickup pin.
5. Supporting multiple pickup points per landmark.
6. Handling ambiguous locations and unavailable pins.
7. Adding admin verification tools.
8. Testing in a staging environment before production.
9. Keeping the existing booking flow available if the AI service fails.

Do not modify the existing application until I explicitly approve the integration phase.

## 15\. Execution workflow

Perform the work in this order:

1. Inspect the current workspace.
2. Create `location-ai/` inside `afu bike/`.
3. Create the virtual environment and dependencies.
4. Research and populate the landmark catalog.
5. Create aliases and source records.
6. Validate and clean the data.
7. Generate labeled query examples.
8. Implement normalization and intent detection.
9. Implement entity extraction.
10. Build search, ranking and ambiguity handling.
11. Build the local database and API.
12. Build the demonstration interface.
13. Run automated tests.
14. Run evaluation and generate reports.
15. Write the README and future integration plan.

Do not stop after scaffolding. Implement the working system, populate the datasets and run the available tests.

If a dependency, internet source or command is unavailable, report the specific limitation and continue with the remaining work. Do not fabricate data or results.

## 16\. Windows setup and running commands

Write the README with exact PowerShell commands from the `afu bike` project root.

The expected workflow should be similar to:

``` powershell
cd .\location-ai
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
python -m scripts.prepare_data
python -m scripts.generate_queries
python -m scripts.import_landmarks
python -m pytest
python -m scripts.evaluate
python -m uvicorn main:app --reload
```

Ensure every documented command matches the actual implementation. Add package initialization files where needed.

Local addresses:

``` text
Demo: http://127.0.0.1:8000/
API documentation: http://127.0.0.1:8000/docs
Health: http://127.0.0.1:8000/health
```

## 17\. Final delivery report

At the end, provide:

- The folder created and its location.
- Files created.
- Number of unique landmark records.
- Number of aliases.
- Number of synthetic queries.
- Number of verified landmark names.
- Number of locally verified pickup points.
- Number of records still needing coordinates.
- Actual test results.
- Actual evaluation results.
- Remaining local verification tasks.
- Exact commands to run the demo.

Confirm whether any files outside `location-ai/` were modified. The intended answer is no.

The final deliverable is a fully working standalone location intelligence prototype inside the existing Afubom Ride workspace, ready for local testing before integration.