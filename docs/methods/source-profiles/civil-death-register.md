# Source profile: civil death register

Repo location: `docs/methods/source-profiles/civil-death-register.md`

The instruction for transcribing civil death entries into `data/source/civil_records/deaths.csv`. It follows `docs/methods/image-only-source-method.md`. The shared parts (context before reading, transcription conventions, place stages, companion review, `comment` conventions, intake and provenance) are as in `civil-marriage-register.md` and `civil-birth-register.md`. This profile gives only what is particular to deaths. Status: in use.

## 1. What is read

Read every entry on every image supplied and show every entry to the user. A focus on one family does not skip entries. One image holds up to ten entries. `image_id` is the number printed at the top of the page. An entry already held is not added again.

## 2. Fields

| Printed | Column in `deaths.csv` |
|---|---|
| Page head | `superintendent_district`, `registrar_district`, `union`, `county` |
| Page number, image number | `page_no`, `image_id` |
| Column 1, number | `entry_no` |
| Column 2, date and place of death | `date_died` (year with day and month), `place_died` |
| Column 3, name and surname | `name`. A "formerly" place or "from" place written under the name goes in `comment` |
| Columns 4 to 7 | `sex`, `condition`, `age`, `rank` |
| Column 8, cause and duration | `cause`, as one string in the order written |
| Column 9, informant | `informant`, `informant_qualification` (with any mark), `informant_residence` |
| Columns 10 and 11 | `date_registered`, `registered_by` |
| Margin notes and struck words | `comment` |

## 3. Cautions

- The age at death is the informant's figure and is the weakest evidence for a birth year (method, standing rules).
- The year written against the date of death can be wrong, especially for a December death registered in January. Keep it as written, and say so in `comment`.
- The informant's relationship is evidence of the family, but it is what was said to the registrar. A change of surname (a married daughter) is not explained in the entry.
- The place of death can be a hospital or workhouse. The home named under the name is not the place of death.

## 4. Entry images

Required, as in the birth profile: `civil-death-<image_id>-<entry_no>.jpg`, the page heading and column headings joined to that entry's row, with a `media.csv` row for each crop that attaches to a townland.

## 5. Key format

`CIV-D-<district>-<year>-<entry>`, the year being that of registration.
