# Places

How the project identifies places and matches the place names written in sources. This describes the current implementation.

## Identity

Logainm (logainm.ie) is the place authority and the Logainm ID is the place key. Records attach to a Logainm ID, never to a name. The project does not build its own gazetteer.

A place that Logainm lacks has no key yet. If a real case turns up, design the solution then.

## Place data

| File | Content |
|---|---|
| `data/source/logainm/<date>/` | Dated snapshot. The manifest, with a SHA-256 for each raw response, is committed. Raw responses stay out of git while the licence question below is open. |
| `data/processed/places/places.csv` | One flat row per place: ID, names, type, parent IDs, coordinates, snapshot date. Generated; do not edit by hand. |
| `data/reference/place_corrections.csv` | Agreed corrections to Logainm's parent IDs, with basis and sources. A correction applies only while Logainm still gives the value it corrects. |
| `data/reference/place_aliases.csv` | Agreed spellings that differ from the townland's Logainm name. |
| `data/reference/civil_parishes.csv`, `data/processed/places/place_names.csv` | Hand-kept parish and barony names used by the site build. |

`python tools/logainm.py fetch|check|build` fetches a snapshot, checks it and builds `places.csv`. Fetching needs an API key in `LOGAINM_API_KEY`, which is never committed. A refresh is a new dated snapshot, not an edit of an old one.

## Townland cases

Every townland in `places.csv` has a research case, whether or not any record has been found for it. Other place types do not.

`python tools/create_townland_cases.py` creates or updates the cases and the index `data/processed/places/townland_cases.csv`. It recognises a case by Logainm ID, so a renamed place keeps its case. It never deletes a case or overwrites authored research.

## Matching

`tools/place_match.py` is the shared matcher for census attachment, civil records and parish registers.

- A written place matches a townland's own name or an agreed alias. Nothing is guessed, and the written value is never changed.
- A source can narrow the candidates: a census return to its DED, a register to its civil parish.
- A name that still fits more than one townland is ambiguous and attaches to nothing.
- Discuss a new spelling with the user before adding it to the alias file. A row there applies to every source that uses the matcher.
- Comparison ignores case, accents, spaces and punctuation. Census matching is stricter (case, accents and extra spaces only), so that reviewed decisions do not change.

Census spellings also have a review file, `data/processed/places/census_spelling_review.csv`, where `tools/attach_census.py` lists what it could not match and keeps the user's decisions. A rejection there overrides an alias.

`python tools/unplaced_report.py` lists what no source could place, and why.

## Attribution and licence

Published pages and the repository credit Logainm: "Irish-language placename data by Logainm, Government of Ireland, licensed under CC BY 4.0."

Logainm's explanatory notes and collected citations are outside that licence and must not be reproduced. Whether raw API responses can be committed is still open.

Decided 2026-12-13: Logainm's historical forms are used only as evidence when checking a possible spelling variant, in the form of a short citation in the notes of the alias concerned (as for Aughnadrin). They are not loaded in bulk or stored as a dataset.
