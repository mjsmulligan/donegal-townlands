# Civil records: data schema (DRAFT for review, 2026-11-28)

Source: the civil registers of births, marriages and deaths (General Register Office), as seen on irishgenealogy.ie or on a register image. Civil registration of Catholic marriages began in 1864 and of all births and deaths in 1864.

Location in the repo: `data/source/civil_records/`.

```
data/source/civil_records/
  SCHEMA.md
  births.csv
  marriages.csv
  deaths.csv
  batches.csv
```

## 1. How this source differs from the parish registers

The Tawnawilly register was one fixed set of pages, transcribed as a single batch. Civil records are added a few at a time, from different places, as the user sources them. So these files are append-only working source files, and each addition is logged in `batches.csv`.

There is no hand-typed adjudication layer like the register's. The register form already has fixed columns, so each form column is a CSV column, kept as written.

## 2. Principles

1. **As written.** Values are kept as the register or site shows them. No spelling is corrected, no date is converted, no name is split or normalised. Reading doubts go in `comment`.
2. **Graduated provenance.** Every row says how far it has been checked (section 4). A row can move up. It is never deleted when it moves.
3. **Append only.** Rows are added. A change to a row is a correction with a reason in `comment`, and a row that gains an entry number is renamed with the old ID kept in `previous_row_id`.
4. **A search is not a conclusion.** `batches.csv` records what was searched. The absence of a record from these files says nothing about the register (CLAUDE.md, no inference from absence).
5. **Stage 2 is derived.** ISO dates, surname families, townlands resolved through Logainm and observation IDs belong to a later derived layer and are never written into these files.

## 3. Keys

- `row_id` is `CIV-<B|M|D>-<district>-<year>-<entry_no>`, where the district is in lower case with no spaces, the year is the year of registration and the entry number has three digits. Example: `CIV-M-mountcharles-1878-006`.
- The entry number is the number printed on the register entry. It restarts each year in each registrar's district, so district, year and entry number together identify a record. A second row with the same key is refused on load.
- A row sourced without an entry number (for example from a research note, loaded through `tools/civil_add.py` as `study_note`) gets a provisional ID `CIV-<B|M|D>-prov-<serial>` and the `comment` says so. When the entry is found the row is renamed and the old ID goes in `previous_row_id`. IDs are never reused.
- `image_id` is the identifier printed on the register image, where there is one. One image can hold several entries.

## 4. Provenance values

| Value | Meaning |
|---|---|
| `study_note` | The user's earlier transcription, not checked against the site or an image |
| `site_transcript` | Copied from the irishgenealogy.ie record page |
| `image_read` | Read from the register image by an assistant, not yet checked by the user |
| `image_checked` | The user has confirmed the row against the image |

All four values are acceptable for inclusion. Provenance says how a row was acquired. It does not say how certain any conclusion drawn from it is, and no row has to be checked against an original register.

## 5. Columns shared by all three files

| Column | Meaning |
|---|---|
| `row_id` | See section 3 |
| `record_type` | birth, marriage or death |
| `previous_row_id` | Earlier ID of a renamed row, otherwise blank |
| `image_id` | Identifier on the register image |
| `page_no` | Printed page number, where there is one |
| `entry_no` | Number printed on the entry |
| `source_url` | The record page or image link, where there is one |
| `provenance` | See section 4 |
| `batch_id` | The sourcing session that added the row (`batches.csv`) |
| `comment` | Reading doubts, marks, margin notes, anything odd |

## 6. Marriage columns (`marriages.csv`)

These follow the nine columns of the marriage register form. The groom's and bride's columns are paired.

| Column | Meaning |
|---|---|
| `church` | Where the marriage was solemnised, as written |
| `registrar_district`, `union`, `county` | As written |
| `date_married`, `date_registered` | As written, not converted |
| `registered_by` | The registrar, as read |
| `groom_name`, `bride_name` | Name and surname as written, one string |
| `groom_age`, `bride_age` | As written |
| `groom_condition`, `bride_condition` | Bachelor, spinster, widow and so on |
| `groom_rank`, `bride_rank` | Rank or profession |
| `groom_residence`, `bride_residence` | Residence at the time of marriage |
| `groom_father_name`, `bride_father_name` | Father's name and surname as written, including "dead" where written |
| `groom_father_rank`, `bride_father_rank` | Rank or profession of the father |
| `minister` | The officiating minister |
| `witness_1`, `witness_2` | The two witnesses |
| `signed_by_mark` | Which of groom, bride, witness_1 and witness_2 signed by mark |

## 7. Birth and death columns (confirmed 2026-11-29)

Confirmed against a full death register page (Laghey, 1930, entries 324 to 333, image number printed top right as 04332987) and against two birth entries (1874 and 1879) supplied by the user as crops. Two points the draft missed: the page heads give a superintendent registrar's district as well as the registrar's district and the union, and the informant's column is one cell that holds the informant's name (or mark), qualification and residence. A birth entry's father's cell holds his residence under his name.

A cell is kept as written. Where one printed column holds several things (the date and the place of birth or death, or the informant's name, qualification and residence), each gets its own CSV column, in the order written.

`births.csv` adds, in this order: `superintendent_district`, `registrar_district`, `union`, `county`, `date_born` (the year is written above the day and month in the cell; keep it with them), `place_born` (the last line of that cell), `child_name` (a forename only on the register, so no surname is written there), `sex`, `father_name`, `father_residence`, `mother_name` (as written, including "formerly" and the maiden surname), `father_rank`, `informant` (the name or mark as written), `informant_qualification` (for example "Present at Birth" or "Father"), `informant_residence`, `date_registered`, `registered_by`, `baptismal_name_added`.

`deaths.csv` adds, in this order: `superintendent_district`, `registrar_district`, `union`, `county`, `date_died` (as for births), `place_died`, `name`, `sex`, `condition`, `age` (as written, for example "74 years"), `rank`, `cause` (with the duration and "Certified" where written), `informant`, `informant_qualification` (for example "Son of Deceased, Present at Death"), `informant_residence`, `date_registered`, `registered_by`.

A note written beside an entry (for example "error in copy only") goes in `comment`, with any word the clerk struck through or wrote over. The marriage form has not been checked for a superintendent registrar's district; `marriages.csv` does not carry one (section 10).

## 8. Batches (`batches.csv`)

One row for each sourcing session: `batch_id`, `date`, `added_by`, `method`, `search_scope` (what was searched or which record was read), `rows_added`, `files` and `note`. Batch IDs have the form `B-YYYY-MM-DD-NN`.

## 9. Rules

- **Privacy** is applied by the source. The registers withhold births under 100 years, marriages under 75 and deaths under 50. The repo's own privacy validator still applies to anything built from these files.
- **Images** are not committed to the repo. `image_id` and `source_url` point at them. The user keeps the originals.
- **Source manifest.** These files are not entered in `data/source/manifest.csv`, because they change with every batch and a checksum would fail each time. `batches.csv` is their log.
- **Validation.** `tools/civil_records.py` (run by `tools/validate.py`) confirms that the columns match this schema, that every row has a unique, well formed ID that agrees with its entry number, a known provenance (a row read from an image needs an `image_id`) and a known batch, that each batch's `rows_added` and `files` agree with the rows that carry its ID, that a previous ID is never a current one, and that the 100/75/50 rule holds for every dated row, by date (`tools/civil_dates.py`). Unresolved places, surnames and persons never fail a row.
- **Study rows.** A row with provenance `study_note` that comes from a table of forenames (the McCadden study) keeps each cell as the study gives it. The study's own row is quoted in `comment`. Where the study table does not say something the schema needs (which party is the groom, what its Location column means), the row carries an assumption and says so in `comment`.
- **Surnames.** Variant spellings such as McAdden for McCadden go through `data/reference/surname_variants.csv` as proposed rows. The user verifies them (McCadden, McAdden and McAdam were verified on 2026-11-29).

## 10. Open items

1. Done 2026-11-29: the birth and death columns are confirmed (section 7).
2. The number printed top right of an image appears to identify it: the 1930 death page prints 04332987 and its file is named 4332987, as the 1878 marriage page prints 06058320. Treated as the `image_id`, and still to be confirmed by the user.
3. Done 2026-11-29: adding records, moving a study row up and renaming a provisional row go through `tools/civil_add.py` (`docs/CIVIL_RECORDS_SESSION.md`). Still to decide: how irishgenealogy.ie page copies are loaded in bulk once the user has several.
4. Check the marriage form for a superintendent registrar's district, and add the column to `marriages.csv` if it prints one.
5. Whether the study's "Donegal district" is the superintendent registrar's district (the page head for Laghey names Donegal there) or the union. Held open; no district is written on the study rows.
6. Done 2026-11-29: the validation check (`tools/civil_records.py`) and the stage 2 observation file (`tools/civil_observations.py`, `docs/CIVIL_RECORDS_DERIVED.md`).
7. Done 2026-11-29: civil events in the townland story (`tools/civil_story.py`, Aghlem and Straness first) and the McCadden corrections list (`data/research/civil_records/mccadden_gedcom_corrections.csv`).
