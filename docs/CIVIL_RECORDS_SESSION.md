# Adding civil records: the session

A session starts with the user attaching images of civil births, marriages and deaths, in any mix and for any townland.
It ends with complete source rows in `data/source/civil_records/` and nothing outstanding: no provisional ID for a new
row, no open question, no unverified spelling left behind. `tools/civil_add.py` makes that the only way in.

## The loop

1. **Read every entry on every image**, one row for each, as written. An image can hold several entries; all of them are
   read and all of them are shown to the user. Reading doubts go in `comment`. Nothing is corrected or normalised.
2. **Write an intake CSV** (kept outside the repo): a `kind` column (birth, marriage, death) and the columns of that kind's
   file. See the header of `tools/civil_add.py`.
3. **Dry run**: `python tools/civil_add.py add intake.csv --method image_read --scope "what was read"`. The tool refuses a
   row that lacks the registrar's district, the entry number, the number printed on the image, the registration date, the
   event date, the place or the principal name, and lists each gap as a question. Ask the user. Put the answers in the
   intake and run again.
4. **The user checks the transcription** against the image, in the session. When they confirm, the method is
   `image_checked`. Until then it is `image_read`, and the session is not over.
5. **Settle what the dry run lists**: a place that matches no townland, and surnames not yet in a verified dictionary row.
   The user decides. A verified place goes into `data/reference/civil_place_aliases.csv` and a verified surname variant into
   `data/reference/surname_variants.csv`, with `authority` `user`, in the same commit. An assistant never verifies.
6. **Apply**: the same command with `--apply`. It writes the rows, logs the batch in `batches.csv` and rebuilds
   `data/processed/civil_records/`. Nothing is written unless the whole result passes `tools/civil_records.py`.
7. **Rebuild and check**: `python tools/build_story.py --all`, `python tools/build.py`, `python tools/validate.py`,
   `python -m pytest -q tests`. Commit on a branch and open a pull request.

## A record already held

A study row (provenance `study_note`) that now has its register image moves up and is not added twice. Put its row ID in a
`replaces` column of the intake row. The row takes its entry ID, keeps the old ID in `previous_row_id`, keeps its original
batch, and its comment records the earlier comment and every value that differs. A row only moves up (`study_note`,
`site_transcript`, `image_read`, `image_checked`), never down. If only the entry was found and the values stand,
`python tools/civil_add.py rename CIV-B-prov-012 --district Donegal --entry 41 --year 1895 [--image-id N]`.

## What the story does with them

A record is recorded as written first. The registration date and registrar are nice to have, never a reason to hold a record up.
A row is told where its place matches a townland (its own name, or a spelling the user verified) and its surname belongs to
a family, which is a surname, grouped only through verified dictionary rows. A surname seen only in the civil records is a
family too. Each event is its own beat at its own date, in its family's thread, including a family the user wrote; the townland and families intros widen their years to take it in, and the family's header slide names it; only children born on one day to the same
parents are one beat. A "Civil records" milestone beside the register and the census says how many births, marriages and
deaths have been gathered for the townland. Certainty follows D5 of `docs/TOWNLAND_STORY_SPEC.md`. See also
`docs/CIVIL_RECORDS_DERIVED.md`.
