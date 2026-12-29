# Data Dictionary

## landmarks.csv
- `id`: stable identifier such as BAM-0001.
- `name`: preserved candidate or canonical name.
- `neighborhood`: supported neighborhood context only.
- `category`: one of the defined location categories.
- `latitude` / `longitude`: blank until independently documented.
- `verification_status`: unverified, name_verified, or pin_verified.
- `plus_code`: only when sourced.

## landmark_aliases.csv
Aliases can be candidate spellings or supported local names. `candidate` is not an established local-name claim.

## location_queries.csv
Generated examples are synthetic. Empty IDs indicate unknown or ambiguous outcomes. Grouped split IDs reduce template leakage.
