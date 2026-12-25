# Source profile: civil marriage register

Repo location: `docs/methods/source-profiles/civil-marriage-register.md`

The single authoritative instruction for transcribing civil marriage entries into `data/source/civil_records/marriages.csv`. It follows the template in `docs/methods/image-only-source-method.md` and requires the context set out in that method's section 3D before any entry is read. Shared method is referred to, not repeated. Status: in use. Reference pages: five certified copies (Donegal 1864, 1879, 1909 to 1910 and 1948 to 1949, and Laghey 1888; 20 entries, batch B-2026-12-20-01) and the earlier batches in `marriages.csv`. They are examples, not exclusive templates.

| Question | Answer |
|---|---|
| Source name and holder | The registrar's register of marriages for each registrar's district (General Register Office, Ireland), read as a certified copy of one register page, from irishgenealogy.ie or an image supplied by the user |
| Reference number and image address pattern | `image_id` is the number printed at the top of the page (eight digits, for example 08044632). One image holds up to four entries. A record page address goes in `source_url` for a `site_transcript`. The user supplies the page images and keeps the originals; a crop of each entry is committed (section 9) |
| Date range and pages supplied | 1864 (civil registration of Catholic marriages began that year) to 1949 so far |
| Pages missing or not supplied | Not tracked by page. `batches.csv` records what each session read. A search is not a conclusion, and absence from the files says nothing about the register |
| Unit of record | One marriage entry: a block of two printed lines (groom, then bride) with its own signature block and margin |
| Page layout and printed columns | Section 3 |
| Hand and clerk conventions | Section 4 |
| Date conventions | Column 2 holds the day and month with the year written below, or the whole date in words ("Twentieth day of February 1879"). The margin gives the registration date. The two can fall in different years (married 30 Dec 1909, registered 4 Jan 1910). Keep both as written, not converted |
| What the source can prove, and what it cannot | It shows that a marriage was registered, with the parties, their fathers, residences at the time, the minister and two witnesses as the registrar's copy gives them. It does not show correct spelling (names and places are often the registrar's rendering of what was said), true age (many entries say only "full" or "full age"), birthplace, or that the parties lived in the registrar's district |
| Corroborating sources, in order of use | Section 2 (the context), then the parish registers where they overlap (Drumhome marriages 1866 to 1881, Tawnawilly 1873 to 1881), then the census (1901, 1911, 1926), Griffith's for places, then local knowledge |
| Known risks | Binding and margin loss on the scan, a registration date clipped by the scan edge, struck or overwritten words, copying errors the registrar flags in the margin, and place names written by ear |
| Transcription protocol | Sections 2 to 6 |
| Key format | `CIV-M-<district>-<year>-<entry>`, for example `CIV-M-donegal-1879-075`. The year is that of registration, or of the event where no registration date is read. A row without an entry number takes `CIV-M-prov-<serial>` (study notes only) |
| Schema differences from the register template | None of the register's raw and resolution columns. A civil row is one CSV row with a column for each printed cell. Doubts and companion outcomes are in `comment` (section 6) |
| Position in the source hierarchy | Primary record of the registration. For dates, civil and census evidence take precedence over a parish register |
| Repo location | `data/source/civil_records/marriages.csv` and `batches.csv`. Derived files in `data/processed/civil_records/` are generated and never edited |

## 1. What is read

Read every entry on every image supplied, and show every entry to the user. A focus on one family or townland does not skip entries: every entry on an image is valid and is transcribed. The registrar's name and the registration date are wanted but never hold a record up, because scans often clip them.

## 2. Context before reading (mandatory)

Both kinds of context are prepared before the first entry on a page is read and stay to hand until the page is finished (method section 3D). They apply to every entry, clear or not. The image remains the primary evidence: context offers candidates the strokes can support and never overrides a clear reading.

**Personal-name context.**

- Read the page head first: registrar's district, union, superintendent registrar's district, year, and the chapel or church named on each entry.
- For the townlands the entries are likely to name, run `python tools/surname_evidence.py lookup "<townland>" --exclude <row id prefix>`. It gives surname counts by townland and parish across the census (1901, 1911, 1926), Griffith's, both parish registers and image-read civil rows, with the source types shown separately. Add candidate surnames to the command to compare them. Count households, not people, and use townland evidence before parish evidence.
- Use `--exclude` for the rows of the page being read once they are in the repo, so an entry never supports its own reading.
- Check the variant files: `data/reference/surname_variants.csv` and `data/reference/given_name_variants.csv`. A verified variant is a link, not a correction.
- Look for recurring families, couples and witnesses in `marriages.csv` and the parish marriages near the same date.
- Ask the user for local and historical knowledge that bears on the page. A fact the user gives is used and recorded in `comment` as `Local:`.

**Geographical context.**

- Build the place pack first: `python tools/place_context.py Drumhome Donegal Killymard --exclude <row id prefix>` lists every townland in the parishes with its Logainm id, verified alias spellings and the surnames most held there, then the towns and streets in the register and the outside places already identified. `python tools/place_context.py --near <townland>` gives the twelve nearest townlands across parish boundaries, for a residence near a parish edge. Add `--out FILE` to write the pack for a companion reader. `--district laghey` takes the civil parishes from `data/reference/registrar_districts.csv`, a provisional mapping agreed with the user that more data will confirm (Donegal covers Donegal, Killymard and Drumhome; Laghey covers Drumhome; Mountcharles is thin). A residence often lies outside the district, so widen with `--near` or more parishes when one fits none.
- The relevant civil parishes are in `data/reference/civil_parishes.csv` (784 Donegal, 785 Drumhome, 801 Killymard). Their townlands are the rows of `data/processed/places/places.csv` with that `civil_parish_id`, with Logainm identifiers. Verified spellings are in `data/reference/place_aliases.csv`, places the user identified outside the area in `data/reference/external_places.csv`, and anything else is checked on Logainm.
- The place register holds the townlands of the three parishes, so a residence that matches none is most likely a misreading or a spelling by ear. It can also be a town, street, mountain, estate or other locality, or a place in a neighbouring parish or further away. Keep every possibility open. When the pack, the aliases and the sound-based leads offer nothing, look for candidates on townlands.ie and logainm.ie as method section 3D sets out (neighbouring parishes first, Inver to the north west for instance) and record what is found as a `Lookup:` lead in `comment`. A lead needs the user's review and is not an identification.
- Do not assume either party lived in the parish or registrar's district. A bride's residence is often in another district.

**If context cannot be prepared** (no evidence for the district, a tool failing, a source not yet transcribed), pause the affected entries, note the limitation in the batch `note` or the row's `comment`, and carry on with what is ready. Do not fall back to reading from the image alone.

## 3. Fields and reading order

Read the head of the page, then each entry from the top.

| Printed | Column in `marriages.csv` | Notes |
|---|---|---|
| The bold page number printed or stamped beside the heading (53, 42, 43, 37, 16 on the reference pages) | `page_no` | "First Page", "Second Page", "Page 1" and any handwritten number go in `comment` |
| The eight digit number printed at the top of the page | `image_id` | |
| Marriage solemnized at the ... Chapel or Church of | `church` | The printed words and the written name together ("Roman Catholic Chapel of St Agathas"). If the heading is blank and the line below names the church, use the line below and say so |
| Registrar's District, Union, County | `registrar_district`, `union`, `county` | |
| Superintendent Registrar's District (page head) | `superintendent_district` | Printed on all five reference pages, as the district name written after the printed words. Blank where the name is not written (the 1879 page) or cannot be read (the 1910 page), with the reason in `comment` |
| Column 1, and Marriage No. in the margin | `entry_no` | Digits. A written-over number is noted |
| Column 2, When married | `date_married` | As written |
| Margin, Registered by me, this ... day of ... | `date_registered` | As written, with the year |
| Margin signature and title | `registered_by` | For example "J. Elliott, Deputy Registrar" |
| Column 3, Name and Surname (first line) | `groom_name` | One string as written |
| Column 3 (second line) | `bride_name` | |
| Columns 4, 5, 6 | `groom_age`, `groom_condition`, `groom_rank` and the `bride_` columns | First line groom, second line bride |
| Column 7, Residence at the Time of Marriage | `groom_residence`, `bride_residence` | As written, including a second word ("Meenadreen Donegal") |
| Column 8, Father's Name and Surname | `groom_father_name`, `bride_father_name` | "(Dead)" or "Deceased" stays with the name |
| Column 9 | `groom_father_rank`, `bride_father_rank` | |
| Married in the ... by me, and the signature | `minister` | With the title as written (P.P., C.C.) |
| This Marriage was solemnized between us | `signed_by_mark` | List who signed by mark: `groom; bride; witness_1; witness_2` |
| In the presence of us | `witness_1`, `witness_2` | |
| Certificate at the foot | `comment` | Dates of the registrar's and the superintendent registrar's certificates, and the first and last entry the certificate names |

Groom and bride fields stay distinct. The groom is the first line of each column and the bride the second. The forms are bilingual in later years (1948 to 1949); the English headings give the same fields in the same order.

## 4. Transcription conventions

- **Values are as written.** No spelling is corrected, no date converted, no name split. Names keep abbreviations (Edwd, Thos, Jos). A prefix written with a space (Mc Adam) is written run together (McAdam) and the comment says so.
- **No inline doubt markers.** A clean value goes in the cell, and the doubt goes in `comment` as "reads X or Y" with the field. A reading that cannot be given leaves the cell empty and the comment says why.
- **Blanks and dashes.** A blank cell, or a dash, is left empty, and a dash is noted in `comment`.
- **Ditto.** A ditto means the same as the previous answer in the record, whatever that answer is (a word, an age, "full", a residence). The transcription keeps what is written: letters ("do", "Do") as written, and a mark with no letters as `ditto mark`. The value it stands for is read from the previous answer and held as interpretation, not typed over the cell; where it matters, say in `comment` which entry it points to. For a ditto in the bride column the previous answer is the groom's entry on the same line, and in a later row it is the entry above.
- **Struck, overwritten and inserted words.** The cell holds the reading that stands. The struck or inserted word and where it sits go in `comment`.
- **Marginal notes.** "Error in copy only", a registrar's initial or a date written beside an entry goes in `comment` as written.
- **Signatures and marks.** The entry's own columns are transcribed in the cells. Where the party's signature, or a later record, gives a nickname form of the name (Mary in the name column, Minnie in the signature and in the census), the name cell holds the nickname form once it is found, and `comment` holds the other form and where each was seen. Where only the signature differs and no nickname is known, the cell holds the name column and `comment` holds the signature form.
- **Two parties with the same name on one page** are two people until evidence shows otherwise. Say so in `comment` when two entries on a page share a name (two Bridget Gillespies, entries 75 and 77, 1879).

## 5. Place transcription, identification and normalisation

Keep three stages apart (method section 3D).

1. **Transcription.** `groom_residence` and `bride_residence` hold the place as written. Nothing is changed.
2. **Identification.** Decide which real place it is, using Logainm, the place register, the aliases and the geography (section 2). A readable name can still have an unresolved identity. When the place register has no candidate, look for candidates as in section 2 (townlands.ie and logainm.ie, as `Lookup:` leads in `comment`); an identification the user has agreed for a place outside the study area goes in `data/reference/external_places.csv`. Leave it unresolved, with the candidates in `comment`, when the evidence does not settle it. A residence is not always a townland.
3. **Normalisation.** An identified place is linked to its project identity in the derived layer. `tools/place_match.py` matches the whole text, then an agreed alias, and for civil rows the part before the first comma ("Meenadreen, Donegal"). The result is `exact`, `alias`, `ambiguous` or `unmatched`. A match is evidence for review, not a correction, and `unmatched` and `ambiguous` stay as they are.

A new spelling is added to `data/reference/place_aliases.csv` only after the user agrees it.

## 6. Reading, companion review and provenance

The primary reader reads each cell with the context to hand. A material uncertainty goes to a companion (method section 3B); a clear entry needs none, and there is no routine second reading of whole pages.

- **The companion is given** the crop of the cell, the primary reading, the question, the name context for the townlands concerned (the `lookup` output with the page excluded), the place context (the parish townlands, the aliases and the candidates), and this profile's notes on the form.
- **The companion judges the handwriting independently.** They say whether context supports, weakens or does not affect the proposed reading, and which part of the reason is visible and which is inferred.
- **Record what context did.** A reading that context helped settle is flagged in `comment` as `Context-assisted:` with what the strokes support, what context gave, and the other readings the strokes allow. Use `Visible:`, `Records:`, `Census:` and `Local:` labels as method section 4A sets out. A context-assisted reading never counts as fresh support for that surname or place.
- **Corrections.** `marriages.csv` is append only. A change to a row is a correction with its reason in `comment`, and the earlier reading stays in the comment.
- **Provenance** is `image_read` (read by the assistant), `image_checked` (the user confirmed it against the image in the session), `site_transcript` or `study_note` (a documented research note, accepted as it stands).

## 7. Consistency checks

Each check raises a question for review. None corrects a reading.

- **Dates.** Registration follows marriage, usually within days or weeks. A longer gap is noted (married October 1948, registered January 1949), and a gap across a year end explains a row ID year that differs from the marriage year.
- **Groom and bride.** The groom's condition is Bachelor or Widower and the bride's Spinster or Widow. A swap suggests the lines were crossed.
- **Fathers.** A father's surname usually matches the party's. A difference (Swiney and McSwine, 1864) is kept as written and flagged. "Dead" and "Deceased" are noted.
- **Residences and places.** Both parties and their fathers' places are compared with the place context. A residence given with a wider place ("Cullionboy Barnesmore") is read for the townland and the wider place separately.
- **Witnesses.** Witnesses are often relatives, or married a few entries earlier or later. Note a witness who matches a party's surname or who appears on the same page.
- **Footer.** The certificate names the first and last couples and their entry numbers. Compare them with the readings of those entries.
- **Parish entries.** Where a parish register holds the same marriage, compare names, residences and witnesses. Differences (Mary for Anna, Owen for Eugenius) are held open and noted, not resolved by choosing one.

## 8. Interpretation and normalisation

Four things stay apart.

| What | Where |
|---|---|
| Original transcription | The cells of `marriages.csv` |
| Contextual interpretation | `comment` (labelled, with context-assisted readings flagged), and open questions in `data/reference/civil_research_questions.csv` (`row_id`, `role`, `question`, `status`, `authority`, `added`). An open question makes that beat say "possibly" |
| Normalised values | `data/processed/civil_records/` (generated by `tools/civil_observations.py`), through the verified rows of `surname_variants.csv`, `given_name_variants.csv` and `place_aliases.csv` |
| Supporting evidence and reasoning | `comment`, and crops kept outside the repo named by `row_id` |

McAdam and McAdden are verified variants of McCadden: the cell keeps what is written and the derived layer groups the family. A discrepancy with another source is never resolved by editing the cell.

## 9. Intake

Accepted transcriptions enter only through `tools/civil_add.py`. The existing columns, formats, provenance values and validation are unchanged.

1. **Intake CSV** (kept outside the repo): a `kind` column set to `marriage`, then any of the columns of `marriages.csv` except `row_id`, `record_type`, `previous_row_id`, `provenance` and `batch_id`, and an optional `replaces`.
2. **Dry run:** `python tools/civil_add.py add intake.csv --method image_read --scope "what was read"`. It asks for what is missing and prints the new IDs, the unmatched places, the surnames in no dictionary row, and, for each, the local evidence and candidate townlands. Those review lines check rows already read with context. They do not replace preparing context before reading.
3. **An image row needs** the registrar's district, entry number, image number, church, date married, groom and bride. A `site_transcript` needs `source_url` in place of `image_id`. A `study_note` needs the date, both names and the research basis in `comment`. No registration date is needed.
4. **Apply:** the same command with `--apply`. It writes the rows, logs the batch in `batches.csv` and rebuilds the derived files. Nothing is written unless `tools/civil_records.py` passes.
5. **A record already held.** A `study_note` row that now has its page moves up, not added twice: put its row ID in `replaces`. The row takes its entry ID and keeps the old ID in `previous_row_id`. A row only moves up. If only the entry number was found, use `python tools/civil_add.py rename CIV-M-prov-012 --district Donegal --entry 41 --year 1895`.
6. **Review without blocking.** Unresolved places and surnames are listed in `data/processed/civil_records/place_review.csv` and `surname_review.csv`. They never block a row.
7. **Entry images (required).** Crop and add an image of every entry to the media library in the same batch, as set out under Entry images below. A batch is not finished without them, and `python tools/validate.py` fails on an image-read row that has none.
8. **Rebuild and check:** `python tools/build_story.py --all`, `python tools/build.py`, `python tools/validate.py`, `python -m pytest -q tests`. Commit on a branch for the user to merge.

Accepted rows appear in the townland story where a party's residence matches the townland (`docs/TOWNLAND_STORY_SPEC.md`). A residence that is unmatched attaches nothing, and the row stays in the data.

Privacy is applied by the source (marriages under 75 years are withheld), so the repo applies no further age check to civil records. 

**Entry images.** Each record has its own image in `docs/media/sources/civil-registers/`, added in the same batch as the row: `civil-marriage-<image_id>-<entry_no>.jpg` (greyscale JPEG, 1800 px wide). It shows that one entry whole: the heading line, the column headings, both lines, the minister, the signatures and witnesses, and the margin where the form has one. Make one for every entry on a supplied page, including entries already held. Look at each crop before committing it: nothing clipped, and nothing of another entry's lines.

A crop whose record attaches to a townland has a row in that folder's `media.csv` naming those townlands. A crop with no townland match is committed without a row, and gets one when its place is identified. Credit: "Image courtesy of the General Register Office" (credit key `gro`). Then rebuild the stories and run `python tools/validate.py`. A story shows the entry crop. Whole pages are not committed.

## 10. Reference examples

| Image | Register | Shows |
|---|---|---|
| 08268643 | Donegal 1864, Killymard | An early page: "Page 1" printed with a stamp 53, a church line left blank in one heading, marks as signatures |
| 08044632 | Donegal 1879 | Four entries, two different women named Bridget Gillespie, a footer naming the first and last entries (75 and 78) |
| 05926308 | Laghey 1888 | A different registrar's district, residences with a second word, "Witness to marks" |
| 05626438 | Donegal 1909 to 1910 | Marriage and registration in different years, a bride who signs another forename |
| 05124429 | Donegal 1948 to 1949 | A bilingual form, struck words under the condition, "error in copy only" notes |

The first reading of this batch was made from the images with no prepared context. Re-reading with context settled several residences (Meenacally for Munnacally and Cullionboy for Cullionteray, 1910; Aughlin, 1910) and corrected a witness (1910 entry 221). That is why context is required before reading and not afterwards.
