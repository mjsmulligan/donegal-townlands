# Adding civil records: the session

A session starts with the user attaching images of civil births, marriages and deaths, in any mix and for any townland.
It ends with accepted source rows in `data/source/civil_records/`, with any unresolved place or surname visible in the
review files. `tools/civil_add.py` is the only way in.

## What a row needs

Only the first two of these decide whether a row is accepted.

| Check | What it asks | Blocks a row |
|---|---|---|
| Structure | known columns, an event date with a four digit year that exists on the calendar, a well formed unique ID, permitted values, no duplicate | yes |
| Provenance | a known provenance, a logged batch with its scope, and what that provenance needs (below) | yes |
| Research resolution | which townland, which family, which person, which relationship | no |

All four provenance values are accepted. No row has to be checked against an original register.

| Provenance | The intake needs |
|---|---|
| `study_note` | event date, principal name or names (both parties for a marriage), and the research basis in `comment`. District, entry number and year together give an entry ID; with a blank entry number the row takes a provisional ID |
| `site_transcript` | the columns for an image row, with `source_url` in place of `image_id` |
| `image_read`, `image_checked` | registrar's district, entry number, image number, event date; a marriage also the chapel, groom and bride; a birth also the place and mother's name; a death also the place and name. No registration date is needed |

## The loop

1. **Read each source**, one row for each entry, as written. Every entry on an image is read and shown to the user.
   Reading doubts and research explanations go in `comment`. Nothing is corrected or normalised.
2. **Write an intake CSV** (kept outside the repo): a `kind` column (birth, marriage, death) and the columns of that kind's
   file. See the header of `tools/civil_add.py`.
3. **Dry run**: `python tools/civil_add.py add intake.csv --method image_read --scope "what was read"`. The tool lists each
   structural or provenance gap as a question. Put the answers in the intake and run again.
4. **Optional check**: if the user checks a transcription against the image, the method is `image_checked`.
5. **Review, without blocking**: the dry run lists places that are not resolved and surnames that are in no verified
   dictionary row. They stay listed in `data/processed/civil_records/place_review.csv` and `surname_review.csv`.
   A residence written as a townland followed by a wider place ("Meenadreen, Donegal") is matched on the part before the
   first comma when the whole text matches nothing; the cell is kept as written. The dry run also prints a line of local
   evidence for each surname no dictionary row holds (`tools/surname_evidence.py`, `docs/methods/cross-source-surname-evidence.md`):
   how many census, Griffith's, register and civil records hold it, for the row's townland and parish, or, where the
   residence is not matched, which townlands hold it most. The evidence informs the review and never blocks a row.
   The townland list covers the townlands around the three parishes, so a residence that matches none is most likely a
   misreading or a spelling by ear, and the dry run prints candidate townlands for it ("place lead"): held names and
   aliases scored by spelling or by a rough sound key, ranked first by whether the person's surname is held there. A lead
   is never applied. Re-read the cell on the image with the candidates in hand, as an expert transcriber would, and put
   what was seen and what was inferred in `comment` (a reading that context settled is context-assisted). A spelling the
   user agrees goes to `data/reference/place_aliases.csv`. A place
   spelling (`data/reference/place_aliases.csv`) or a surname variant (`data/reference/surname_variants.csv`) is
   added only after it has been discussed with the user and agreed.
6. **Apply**: the same command with `--apply`. It writes the rows, logs the batch in `batches.csv` and rebuilds
   `data/processed/civil_records/`. Nothing is written unless the whole result passes `tools/civil_records.py`.
7. **Rebuild and check**: `python tools/build_story.py --all`, `python tools/build.py`, `python tools/validate.py`,
   `python -m pytest -q tests`. Commit on a branch and open a pull request.

## Open research questions

Where the research has a specific unresolved question about whether a record places someone at the townland, add a row to
`data/reference/civil_research_questions.csv`: `row_id`, `role` (blank for every party), `question`, `status` (`open` or
`resolved`), `authority`, `added`. An open row makes that beat say "possibly". A provenance value or an explanatory
`comment` never does this by itself.

## A record already held

A study row (provenance `study_note`) that now has its register image moves up and is not added twice. Put its row ID in a
`replaces` column of the intake row. The row takes its entry ID, keeps the old ID in `previous_row_id`, keeps its original
batch, and its comment records the earlier comment and every value that differs. A row only moves up (`study_note`,
`site_transcript`, `image_read`, `image_checked`), never down. If only the entry was found and the values stand,
`python tools/civil_add.py rename CIV-B-prov-012 --district Donegal --entry 41 --year 1895 [--image-id N]`.

## What the story does with them

A record is recorded as written first. The registrar is nice to have, never a reason to hold a record up, and no record needs a registration date.
A row is told where its place matches a townland (its own name, or a spelling the user verified) and its surname belongs to
a family, which is a surname, grouped only through verified dictionary rows. A surname seen only in the civil records is a
family too. Each event is its own beat at its own date, in its family's thread, including a family the user wrote; the townland and families intros widen their years to take it in, and the family's header slide names it; only children born on one day to the same
parents are one beat. A "Civil records" milestone beside the register and the census says how many births, marriages and
deaths have been gathered for the townland. Certainty follows section 4 of
`docs/CIVIL_RECORDS_DERIVED.md`, which also covers civil-only families (4.1). See also
`docs/CIVIL_RECORDS_DERIVED.md`.
