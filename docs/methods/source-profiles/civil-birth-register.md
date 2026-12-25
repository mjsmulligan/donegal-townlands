# Source profile: civil birth register

Repo location: `docs/methods/source-profiles/civil-birth-register.md`

The single authoritative instruction for transcribing civil birth entries into `data/source/civil_records/births.csv`. It follows the template in `docs/methods/image-only-source-method.md` and requires the context set out in that method's section 3D before any entry is read. Shared method is referred to, not repeated. Status: in use. Reference pages: three image-read pages (Donegal 1867 entries 282 to 291 and 1868 entries 36 to 45, Laghey 1867 entries 431 to 440). They are examples, not exclusive templates. The fields were checked against the schema as it stood before this migration, the validator and those 30 image-read rows. Seven further pages (64 entries, 1867 to 1913) were read with the context-first protocol and added in batch B-2026-12-22-01.

The civil marriage profile (`civil-marriage-register.md`) sets out the shared parts in full: the context preparation commands, the place stages, companion review, the `comment` conventions and the intake loop. This profile gives what is particular to births and does not repeat them. Where it says "as for marriages", follow that profile's section.

| Question | Answer |
|---|---|
| Source name and holder | The registrar's register of births for each registrar's district (General Register Office, Ireland), read as a certified copy of one register page, from irishgenealogy.ie or an image supplied by the user |
| Reference number and image address pattern | `image_id` is the number printed at the top of the page (eight digits, for example 02258546). One image holds about ten entries. A record page address goes in `source_url` for a `site_transcript`. Images are supplied by the user; an image of each entry is published, not the whole page (see Credit and publishing) |
| Date range and pages supplied | Civil registration of births began in 1864. Image-read rows so far are 1867 and 1868. Study-note rows (the McCadden study) have provisional IDs |
| Pages missing or not supplied | Not tracked by page. `batches.csv` records what each session read. A search is not a conclusion |
| Unit of record | One birth entry: one printed row across the page |
| Page layout and printed columns | Section 3 |
| Hand and clerk conventions | Section 4 |
| Date conventions | In the date and place cell the year is written above the day and month, and the date is often in words ("Twenty Fourth July 1868"). The registration date is in its own column. Keep both as written. A late registration is recorded as it reads |
| What the source can prove, and what it cannot | It shows that a birth was registered, with the child, the parents, the place, the informant and the dates as the registrar gives them. It does not show correct spelling (names and places are the registrar's rendering), the child's later name (the entry often has a forename only, and the baptismal name may be added later), or that the parents lived at the place of birth |
| Corroborating sources, in order of use | The context (section 2), then the baptism in a parish register where one overlaps (Drumhome from 1866, Tawnawilly from 1872), then the census, then local knowledge |
| Known risks | A struck name or surname rewritten on the entry, a mother's maiden surname that repeats the father's, a margin note the scan cuts off, and place names written by ear |
| Transcription protocol | Sections 2 to 6 |
| Key format | `CIV-B-<district>-<year>-<entry>`, for example `CIV-B-donegal-1868-044`. The year is that of registration, or of the event where no registration date is read. A row without an entry number takes `CIV-B-prov-<serial>` (study notes only) |
| Schema differences from the register template | None of the register's raw and resolution columns. A civil row is one CSV row with a column for each printed cell. Doubts and companion outcomes are in `comment` |
| Position in the source hierarchy | Primary record of the registration. Civil and census evidence take precedence over a parish register for dates |
| Repo location | `data/source/civil_records/births.csv` and `batches.csv`. Derived files in `data/processed/civil_records/` are generated and never edited |

## 1. What is read

Read every entry on every image supplied and show every entry to the user. A focus on one family or townland does not skip entries. The registrar and the registration date are wanted but never hold a record up.

## 2. Context before reading (mandatory)

Both kinds of context are prepared before the first entry on a page is read and stay to hand until the page is finished, exactly as in the marriage profile's section 2 and method section 3D: the surname evidence for the likely townlands (`python tools/surname_evidence.py lookup "<townland>" --exclude <row id prefix>`), the surname and given-name variant files, recurring families, and local knowledge from the user; and the place context from `civil_parishes.csv`, `places.csv`, `place_aliases.csv`, `external_places.csv` and Logainm. If either is missing, pause the affected entries and note why. Do not fall back to reading from the image alone.

Points particular to births:

- The place of birth, the father's residence and the informant's residence can differ, so each is read against the place context separately.
- A mother's maiden surname is a surname like any other. Look for it in the townland evidence, and compare candidate maiden surnames with the families the father's townland holds.
- A child often has several siblings in the same register at other dates. Look for the same parents earlier in the file and in the census.

## 3. Fields and reading order

Read the head of the page, then each entry across the row.

| Printed | Column in `births.csv` | Notes |
|---|---|---|
| Page head | `superintendent_district`, `registrar_district`, `union`, `county` | |
| The bold page number printed or stamped on the page | `page_no` | |
| The eight digit number printed at the top of the page | `image_id` | |
| Column 1, number | `entry_no` | Digits. A written-over number is noted |
| Column 2, when and where born | `date_born` | The year written above the day and month stays with them |
| Column 2, last line | `place_born` | As written |
| Column 3, name, if any | `child_name` | The forename as the register gives it, then the father's surname (see section 4, The child's surname) |
| Column 4, sex | `sex` | |
| Column 5, name and surname of father | `father_name` | The residence under the name goes in `father_residence`. A parish added in the cell goes in `comment` |
| Column 6, name and maiden surname of mother | `mother_name` | As written, including "formerly" and the maiden surname |
| Column 7, rank or profession of father | `father_rank` | |
| Column 8, signature, qualification and residence of informant | `informant`, `informant_qualification`, `informant_residence` | The name or mark as written, then the qualification ("Father, his mark", "Present at Birth"), then the residence |
| Column 9, when registered | `date_registered` | As written |
| Column 10, signature of registrar | `registered_by` | With the title as written ("James Davis, Registrar") |
| Column 11, baptismal name if added after registration | `baptismal_name_added` | |
| Certificate at the foot | `comment` | Dates and signatories, and the entry numbers it names |

A cell holds the printed column as written. Where one printed column holds several things (date and place, or informant, qualification and residence), each gets its own CSV column in the order written. The mother and father fields stay distinct.

## 4. Transcription conventions

These are the same as for marriages (the marriage profile's section 4): as written, no inline doubt markers, blanks and dashes left empty, ditto as `do` or `ditto mark` (meaning the same as the previous answer in the record, see the marriage profile), struck words in `comment`, margin notes in `comment`. In addition:

- **A struck and rewritten name.** The cell holds the reading that stands and `comment` records the struck word and where it sits ("Patrick struck out and written Anthony").
- **A name added in the margin or an annotation** ("declaration received", a second signatory) goes in `comment`.
- **The child's surname.** The register gives the child's forename only. When reading an image, add the father's surname to `child_name` (forename, then the father's surname as read, with Mc run together). This is the user's own practice, agreed 2026-12-22, and it applies to every `image_read` birth row. The surname is never doubted separately: it is the father's, and a doubt about it is a doubt about the father's name, noted in `comment`. Where the father's name is a dash or blank, leave the forename alone and the child has no family. Study-note rows already carry the surname. As a safeguard, `tools/civil_story.py` places a child that has no surname of its own in the father's family.
- **The informant's qualification** is kept with any "his mark" or "her mark" in `informant_qualification`.
- **A mother's maiden name** that repeats the father's, or that is written twice, is kept as written and noted.

## 5. Place transcription, identification and normalisation

As for marriages. `place_born`, `father_residence` and `informant_residence` hold the place as written; identification uses the place context and may stay unresolved, but a place that matches nothing is looked up on townlands.ie and logainm.ie first, as for marriages, and any candidate is a `Lookup:` lead in `comment` for the user's review; normalisation is the derived layer's match through `tools/place_match.py`. A place can be a townland, town, street, mountain, estate or another locality. A new spelling goes to `place_aliases.csv` only after the user agrees it.

## 6. Reading, companion review and provenance

As for marriages. The companion receives the crop, the primary reading, the question, the name and place context and this profile's notes. They say whether context supports, weakens or does not affect the reading. A context-assisted reading is flagged in `comment` as `Context-assisted:`. Corrections are made with a reason in `comment`, and the earlier reading stays there. Provenance is `image_read`, `image_checked`, `site_transcript` or `study_note`.

## 7. Consistency checks

Each check raises a question for review. None corrects a reading.

- **Dates.** The birth precedes the registration. A late registration or a margin declaration is noted. The date as written is a real date.
- **Parents.** The mother's surname after "formerly" is her maiden name. The father's surname and the mother's married surname agree. Where the maiden surname repeats the father's surname, check the reading.
- **Informant.** The qualification fits the informant (the father, the mother, present at the birth). A person who signs by mark has the mark noted.
- **Places.** The place of birth, the father's residence and the informant's residence are compared with the place context and with each other.
- **Entry sequence.** Entry numbers run in order on the page. Compare the numbers the certificate names.
- **Siblings.** The same parents in other entries should have plausible birth intervals. Twins on one date are noted.
- **Parish entries.** Where a baptism overlaps, compare the names, the date and the sponsors. Differences are held open and not resolved by choosing one.

## 8. Interpretation and normalisation

The same four layers as for marriages: the cells of `births.csv` (original), `comment` and `data/reference/civil_research_questions.csv` (interpretation), the generated `data/processed/civil_records/` through the verified variant and alias files (normalised), and `comment` with crops kept outside the repo (evidence). A discrepancy with another source is never resolved by editing a cell.

## 9. Intake

As for marriages, through `tools/civil_add.py` with `kind` set to `birth`. An image row needs the registrar's district, entry number, image number, date born, place born and mother's name. A `site_transcript` needs `source_url` in place of `image_id`. A `study_note` needs the date, the principal names (the child, the father or the mother) and the research basis in `comment`. No registration date is needed. Births under 100 years are withheld at the source, so the repo applies no further age check.

## 10. Reference examples

| Image | Register | Shows |
|---|---|---|
| 02285462 | Donegal 1867, page 37, entries 282 to 291 | The father's cell adding a parish, a surname struck and rewritten for both parents, late registrations signed by a deputy superintendent |
| 02258546 | Donegal 1868, page 32, entries 36 to 45 | A name struck and rewritten (Patrick to Anthony), a maiden surname read as a variant (Curriskin for Curristan), an informant cell rewritten |
| 02285472 | Laghey 1867, page 47, entries 431 to 440 | Places that needed the user's local knowledge (Ought for Oughtnadrin, Ballykillowen, Aghadowey), a struck "Fourth" above the registration date, a margin note |

## Credit and publishing

Entry images are a required intake step, as in the marriage profile's section 9: a batch is not finished without them, and `python tools/validate.py` fails on an image-read row that has none.

Each record has its own image in `docs/media/sources/civil-registers/`, added in the same batch as the row: `civil-birth-<image_id>-<entry_no>.jpg` (greyscale JPEG, 1800 px wide). It joins the page heading and column headings to that one entry's row, cut from the same page. Straighten a tilted page first. Make one for every entry on a supplied page, and look at each before committing it: nothing clipped, and no other entry's writing beyond unavoidable strokes. A crop that attaches to a townland has a row in that folder's `media.csv` naming those townlands. Credit: "Image courtesy of the General Register Office" (credit key `gro`). Then rebuild the stories and run `python tools/validate.py`.
