# Source profile: Drumhome (Drumholm) parish register

Repo location: `docs/methods/source-profiles/drumhome-register.md`

Follows the template in `docs/methods/image-only-source-method.md`. Status: draft. Baptism pages 4 to 9 and marriage images 4 to 15 read from native-size crops. Built from the NLI parish page and the first record spreads (baptism images 4 and 5, marriage image 4). Items marked "to confirm" need checking against the images.

| Question | Answer |
|---|---|
| Source name and holder | Drumholm parish register, Diocese of Raphoe, County Donegal. National Library of Ireland parish registers site: https://registers.nli.ie/parishes/1005 |
| Name forms | NLI heading is Drumholm. NLI lists the variant forms Ballintra and Drumhome. The repo uses Drumhome. Record the form as written on each page, and the Logainm form separately |
| Reference number and image address pattern | Baptisms: microfilm 04599/06, image identifier `vtls000631918_NNN`, where NNN is the three-digit image number (image 5 is `vtls000631918_005`, and the supplied image files for images 4 and 5 are named the same way). High-resolution image files: `https://registers.nli.ie/static/high/000631918/vtls000631918_NNN.jpg` (confirmed by the user for image 001, the title page). The viewer page address used in the `image_url` column is `https://registers.nli.ie/pages/vtls000631918_NNN`, the same pattern as the Tawnawilly files, not yet opened for Drumhome. The site disallows automated fetching, so images have to be supplied by hand. Marriages: microfilm 04599/07, image identifier `vtls000631919_NNN`, high-resolution files at `https://registers.nli.ie/static/high/000631919/vtls000631919_NNN.jpg` (confirmed by the user for image 004) |
| Date range and pages supplied | Baptisms 17 Jun 1866 to 25 Mar 1881, 74 images. Marriages 12 Aug 1866 to 27 Feb 1881, 34 images. Baptism images, from the NLI multi-page view: images 1 to 3 are front matter (a title page, a small loose slip and a plain cover), records run from image 4 to image 73, and image 74 is the plain back cover. That is 70 record images. The marriage file's structure is still to check |
| Pages missing or not supplied | None apparent in the baptism thumbnails, since the sequence runs unbroken from image 4 to 73. Continuity of the entry numbering still needs checking against the images. Marriage file to check |
| Unit of record | An event: one baptism or one marriage per entry. Two microfilms, so two separate files as for Tawnawilly |
| Page layout and printed columns | Printed Latin form with ruled columns. Each baptism image is a double-page spread. Left page: entry number, baptised forename, surname, birth day, birth month, parents' names (father, then mother), residence. Right page: baptism day, baptism month, baptiser, sponsors (two names, one per line), remarks. The right page has no entry number, so its rows are matched to the left page by row position. The first spread has 16 rows per page. Whether entry numbers restart each year is to confirm |
| Hand and clerk conventions | Forenames are Latinised for children, parents and sponsors (for example Joannes, Jacobus, Patricius, Margarita, Brigida), while surnames are in English spelling. The mother's surname appears to be given on each row. Two baptisers appear on the first spread: Joannes Ward with an abbreviated title, and Joannes Collins as vicarius or curate. Record as written. A struck-through surname occurs at entry 9. Further conventions, and whether the clerk changes between years, to confirm over more pages |
| Date conventions | The year is printed once in the page heading (Anno Domini 1866) and not repeated on each row, so it must be carried from the heading. Each row has two dates: birth on the left page and baptism on the right page. The day is an ordinal (9th, 3rd) and the month is in Latin genitive (Junii, Julii, Augusti). NLI's start date of 17 Jun 1866 matches the baptism date of entry 1 as I read it, so NLI seems to date the volume by baptism. Out-of-sequence entries to confirm |
| What the source can prove | That a baptism or marriage was recorded, with names, townlands, sponsors and witnesses as the clerk wrote them |
| What the source cannot prove | Correct spelling, and legal identity of parties from the register alone |
| Corroborating sources, in order of use | Surname and townland dictionaries (see risks), then internal links (same couple, siblings, repeat sponsors, marriage witnesses who reappear as sponsors), then 1901, 1911 and 1926 census, then civil records captured as their own source, then local knowledge |
| Known risks | The townland dictionary in the project was built for the current area of work and does not cover the whole parish. Decision (the user, 5 Dec 2026): the wider parish is out of current scope, and townlands or surnames missing from the dictionaries are added as they turn up, each with its source. Damage on the first spread: a torn left edge near entries 5, 6 and 16, plus staining. From the thumbnails, many spreads from roughly image 30 to image 60 look darker or unevenly exposed, often on one side of the spread, so legibility may drop in the middle of the volume. The loose slip at image 2 and the title page at image 1 should be read, since they may carry information about the register. Everything else to confirm from the images |
| Key format | Same `row_id` pattern as the Tawnawilly files: prefix, type letter, three-digit page and unpadded record number, for example `DRH-B-p004-r1` and `DRH-M-p004-r1`. The prefix DRH is agreed (user, 2026-12-06). Record numbers may repeat across pages, so page stays in the key |
| Schema differences from the register template | Same file columns as the Tawnawilly raw files: `row_id`, `record_type`, `page`, `record_no`, `image_url`, `reading_1_source`, `reading_1`, `reading_2_source`, `reading_2`, `status`, the `resolved_reading` and `resolution_*` columns, and `comment`. New rows start as `single_reader` with the resolution columns empty. The reading string needs more fields than Tawnawilly because Drumhome records more. Baptisms: `baptism date | forename surname | B: birth date | F: father | M: mother | residence | S: sponsors | baptiser`, with `Rem:` added when the clerk wrote a remark. Marriages: `date | groom x bride | R: residences | Imp: impediment | W: witnesses | WR: witness residences | priest`, with `Rem:` added for remarks. Tawnawilly's own markers (F:, M:, S:, W:) are kept, and B:, R:, Imp:, WR: and Rem: are the agreed additions (user, 2026-12-06). As in the Tawnawilly files, Latin months are written as English abbreviations and the year is carried from the page heading, with a note. Uncertain readings carry `[?]`. The right page has no entry number, so each reading joins the left and right page by row. Marriage image 4 now also carries the parents (`Par:`), the parents' residences (`PR:`) and the Latin banns note (`Banns:`), proposed additions awaiting the user's confirmation, in the order `date | groom x bride | R: | Par: | PR: | Imp: | W: | WR: | priest | Banns: | Rem:`. Parents are kept as the clerk wrote them, in the genitive (Joannis Devenny) |
| Position in the source hierarchy | Primary record of the event, with an interpretive spelling layer. Civil and census evidence take precedence where they conflict on dates |
| Repo location | Raw files in `data/source/nli_parish/drumhome/raw/` (`drumhome_baptisms_raw.csv`, `drumhome_marriages_raw.csv`), listed in `data/source/manifest.csv`. `SCHEMA.md` in `data/source/nli_parish/drumhome/` records the differences from Tawnawilly. The folder name drumhome matches the Logainm civil parish name Drumhome (Logainm 785), as in `data/reference/civil_parishes.csv`. The user expects to resolve many readings himself, so `resolved_reading` stays empty until a reading is resolved, by him or after a companion review (method section 3B) |
| Context to prepare before reading | Personal-name context: `python tools/surname_evidence.py lookup "<townland>"` for the townlands likely on the page, the variant files, recurring families in the register, and local knowledge from the user. Geographical context: `python tools/place_context.py Drumhome` (add `--near <townland>` near the parish edge), the verified aliases and the outside places already identified. Both are prepared before a page is read and given to the companion with the crop, the reading and the question (method section 3D) |
| Place handling | Transcribe the residence as written, identify it (a townland, town, street or a place outside the parish, or unresolved), then normalise an identified place to its project identity. The place check classes and suggests; it never corrects. Unmatched and ambiguous residences stay as they are (method section 3D) |

## Observations from image 4 (first record spread)

These are layout observations from a first look, not a transcription. Readings of names and dates are provisional and are not stage 1 data.

- The year sits in the page heading, so each row needs the year carried forward.
- Entries 2 and 3 appear to share parents, birth date and residence, which suggests twins. To confirm from the full-size image.
- The top margin and the remarks column carry numeric marks (for example 66) that look like later archive or indexing marks rather than clerk entries. Treat them as non-register unless shown otherwise.
- If every spread carried 16 rows, 70 record images would hold roughly 1,100 baptisms. This is a rough guide only, since later spreads may differ.
- Contrast is good on the left page and fades toward the lower right of the right page.
- Image 5 (second spread): entries 17 to 32 continue the numbering from image 4, so the numbering runs continuously through at least the rest of 1866. Whether it restarts each year is still to confirm.
- The clerk prints leaf numbers at the top of each page (3 and 4 on image 5), so the NLI image number differs from the clerk's leaf number. Keep the key on the image number and record the leaf numbers in the comment or a separate column.
- Image quality varies between spreads. On image 5 the left page is clear, but a tear along the binding crosses the residence column, and the right page fades toward the lower right.

## Observations from marriage image 4

First look at the marriage volume (microfilm 04599/07). Layout observations only. Readings are in `drumhome_marriages_raw.csv` and are provisional.

- Image 4 carries the title "Liber Matrimoniorum", entry number 1 and a first date of 12 August (1866), which matches NLI's start date of 12 Aug 1866. It looks like the first record spread, but the structure of the other images in the 34 is still to check.
- The spread holds 13 entries, each taking two lines, groom on the first line and bride on the second. Baptisms had 16 rows per spread.
- Left page columns: entry number, forenames, surnames, residences, parents (filius or filia of father and mother), parents' residences, and a Latin note on the banns (denuntiationes), which often records a dispensation.
- Right page columns: impediment (usually Nullum, or a dispensation for consanguinity), date, officiating priest, two witnesses, witnesses' residences, and remarks (for example that the groom or bride was a widower or widow).
- The printed heading gives the year as 1866-67, and the year 1867 is written beside the date in January. Dates give only day and month, so the year has to be carried from the heading and any inline year.
- The priest is Joannes Ward on nearly every row, with the abbreviated title as in the baptism register.
- No leaf numbers are printed on this spread, unlike the baptism pages. Key format: `DRH-M-p004-r001`, using the NLI image number.
- Entry 7 appears struck through or faded across both pages. Numeric marks in the remarks column look like later archive marks.
- Entry 3 may be the same couple as the parents at baptism p004 r001 (Joannes Brady and Anna Scott of Ballintra), but the marriage date is after the baptism, so this is only a lead.
- Each row holds two people, so the reading follows the Tawnawilly marriage format (`date | groom x bride | W: witnesses | priest`) and adds residence, impediment and witness residence fields. See the schema row above.

## Notes from the NLI page

- Same microfilm series as Tawnawilly (04599), same diocese (Raphoe), and the date ranges overlap, so the clerk conventions and the template may carry over. Do not assume this until the pages are read.
- The baptism register starts about six years earlier than Tawnawilly's, and the marriage register begins in 1866 as well. This extends the span for linking families to the 1901 census and to civil records, which began in 1864.
- NLI notes that more information on the registers may be found at Irish Ancestors and Roots Ireland. Treat those as separate sources with their own stage 1 capture if used.

## Transcription protocol for this register

This protocol is specific to this register's images. The method (section 3A of `docs/methods/image-only-source-method.md`) only says what a protocol must cover. Another register, or an estate paper, needs its own.


- **Image to read from.** The original high-resolution download, never an overview. Reading from a reduced view is a draft, not a first reading.
- **Image size.** Baptism images are about 6792 x 4392 (image 4) and 6720 x 4368 (image 5), grayscale. Row lines sit about 202 px apart at native size, 16 rows per page, starting near y = 584 on image 4. Marriage images are about 6744 to 6792 wide and 4128 to 4224 high, with entries about 237 px apart (see the marriage notes below).
- **How the page is cut.** Cut along the printed row lines (found from a row-darkness profile), not at fixed pixel heights, which split rows. Four crops per row band. A: entry number, forename, surname (left of x about 1550). B: birth day and month, parents, residence (x about 1450 to 3250). C: baptism day and month and baptiser (x about 3050 to 4750). D: sponsors and remarks (x about 4650 to 6650). Bands of four rows.
- **Enhancement.** Autocontrast on the crop only. Originals are kept, no sharpening or thresholding.
- **Baptism day.** The baptism day sits against the binding shadow on the right page, and its first digit is often lost. Entries 4 and 6 to 9 on image 4 stay unresolved for this reason. Give column C extra margin on the left and try a second contrast setting there.
- **Margin marks.** Numbers such as 66, 58 and 1919 in the remarks column look like later archive marks. Leave them out of the reading and mention them in the comment.
- **Torn rows.** Entry numbers torn away are inferred from sequence and said so in the comment.
- **Doubt markers and evidence.** `[?]`, `[illegible]`, `[torn]`, `[struck: ...]`, `[blank]`, `[not read]`. Gaps are not filled in the reading. Keep the crop for every `[?]`, named by `row_id`, outside the repo.
- **Reference check against the parish townlands.** The residences are a finite list: Logainm gives 106 townlands for Drumhome civil parish; they are the townlands with civil parish 785 in `data/processed/places/places.csv`, the one place layer (the separate list `drumhome_parish_townlands.csv` was retired on 2026-12-11). Have the list to hand before reading (`python tools/place_context.py Drumhome` gives the townlands with their aliases and the surnames held there), and read each residence from the crop as written, using the list as context for candidates the strokes can support. A residence may also be a town, street or place outside the parish, so keep those open. Flag readings made with the list as context-assisted, as method section 3D says. Then run `python tools/register_places_check.py baptisms|marriages --out FILE` as a review after reading. It classes each residence as `in_parish` (the full name, or the same name apart from case and suffixes such as Mountain or Uplands when only one townland fits), `parish_ambiguous` (the name fits more than one townland once a suffix is set aside, for example Carrick for Carrick East and Carrick West; every candidate is listed for review), `verified_alias`, `near_parish` (a spelling variant, with candidates and a similarity score), `known_elsewhere` or `near_elsewhere` (a place held in `places.csv` outside the parish), or `unmatched`. Then take a second look at the crop for every doubtful, near or unmatched residence, with the candidates in mind, and record in the comment when a candidate settled the reading. The reading string keeps the clerk's spelling. Spellings the user has verified go in `data/reference/register_place_aliases.csv` (same columns as `civil_place_aliases.csv`; kept separate because the civil file's check needs every target to be in `places.csv`, and 62 of the 106 Drumhome townlands are not yet). The checker reads both files, and a verified alias is reported as `verified_alias`. Any other near match is a lead for the user's review, not a correction, and an unmatched residence is kept as written, since it may be a local name, a place in another parish (Ballyshannon, Glenties) or a misreading. The check is read-only.
- **Companion reading.** Follows section 3B of the method; there is no blind second reading. For each material uncertainty the primary reader keeps the crop named by `row_id` (the A to D baptism crops, or the A to E marriage crops, set out above and below) and writes a short question naming the field, for example "F: Nicholas or Michael McCabe?" or "Baptism day, first digit lost in the binding". The companion is given that crop (with the neighbouring crop where the field runs across the gutter, such as the baptism day in column C), the primary reading string and the question, plus the notes in this profile on the Latin forenames, the genitive parents' names, the ordinal days and Latin months, and the margin archive marks. They may cut a wider or differently contrasted crop from the native image to check a point, under the same enhancement rule. They answer each question as agree, prefer another reading, more than one plausible or cannot settle, with a reason that says what is visible and what is inferred (for example the same name written by the clerk at another entry, or a family link such as the repeat parents noted in the marriage findings). Residence questions may use the reference check candidates, but the companion records whether the stroke forms support the candidate or only the list does. The outcome is entered by the primary reader as set out in `data/source/nli_parish/drumhome/SCHEMA.md`. Clear rows stay single reader.
- **Checks.** Entry numbers in sequence, dates in order, baptism not before birth, repeated names spelled consistently or the difference noted.

The test and reading notes below are dated records of what was done. Where they say a second reader is still needed, they were written before companion reading replaced blind second reading (8 Dec 2026); the open readings now go to a companion as set out above.

### Test on baptism page 4 (6 Dec 2026)

Rows 1 to 16 re-read from crops (reading_1 in the raw file was replaced by the crop reading). Uncertain marks fell from 59 to 26. Corrections to the overview reading included the father of entry 12 (Nicholas McCabe, not Jacobus), the sponsors of entry 12 (Jacobus and Brigida Kelly, not Hilley), the mother of entry 11 (Regan, not Ryan), the father of entry 16 (Joannes Kennedy, not Jacobus), the birth day of entry 9 (10 Aug, not 15 Aug) and the forename of entry 4 (Eleanora). Entry 15 gained a `[?]` because Jamieson against Jamison is now flagged. Still open: baptism days for entries 4 and 6 to 9, and several residences (Mullynash, Roscully, Birragh, Drumaneel). A second reader is still needed.

### Page 5 (6 Dec 2026)

The image is cleaner than page 4, with sharp ruling, and the right-page day column is readable throughout (the binding shadow is much weaker). Uncertain marks fell from 45 to 28 across the 16 rows. The overview reading was already good here, so the gain was smaller than on page 4. The crops settled the entry 20 mother and sponsors (Gildea), the entry 31 father (Daniel Carron, not David), the residences of entries 22 (Roscilly), 26 (Laghey Mountain) and 28 (Ballintra), and the birth day of entry 19 (23 Sep). The remarks note at entry 32 stays largely illegible.

### Marriage image 4 (6 Dec 2026)

Native size is 6768 x 4224. Entries are 237.5 px apart and start near y = 600, with two lines per entry (groom, then bride), 13 entries. Different crop profile from baptisms: bands of three or four entries, and five column groups. A is entry number, forenames, surnames and residences (x 3 to 23.5 percent of width). B is parents (22 to 37 percent). C is parents' residences and the banns note (35 to 48 percent). D is impediment, date and priest (50 to 70 percent). E is witnesses, their residences and remarks (68 to 97 percent). Results: parents, parents' residences and banns notes are all readable, and entries 1 to 6 and 8 to 13 are legible. Entry 7 is faded across both pages and cannot be read even at native size, so it is recorded as illegible with the legible fragments noted. Entry 8's groom is also too faint to read. Several entries carry dispensations for consanguinity (entries 6, 10 and 11) and for banns. The right page is darker near the binding, and numeric marks (92, 93, 1923, 1889) in the remarks column look like later archive marks.

### Pages 6 to 9 (6 Dec 2026)

Entries 33 to 95, read from row-aligned crops. Findings:

- Entry numbers do not restart at the new year: entry 33 (25 Dec 1866) is followed by entry 34 (7 Jan 1867). Image 6 is headed 1866-7. They may restart at some later year end, still to check.
- Image 7 numbers two entries 52, so the second is keyed `DRH-B-p007-r52b`. Image 7 therefore holds 16 rows (49 to 63 plus 52b), and image 8 begins at entry 64.
- Image 8 entry 64 carries a later note in a different hand about a marriage in 1909. It is recorded in `Rem:` and flagged in the comment, since it is not part of the 1867 entry.
- From image 8 on there are remarks of private baptism, conditionally baptised ("Privatim baptizatum. Sub conditione baptizari"), and several rows with a blank surname, father or first sponsor.
- Some birth days are later than the baptism day (entries 54, 75, 89). They are marked `[?]` and left for the second reader.
- Image 9 is the cleanest, with the column headings visible (Baptizandi Nomen, Cognomen, Nomina Parentum, Nomina Patrinorum), and the right page darkens toward the binding on all four images.
- Uncertain marks: 78 across the 64 rows, from first reading only.

### Residence check on the first 77 baptisms and 13 marriages (7 Dec 2026)

Of 96 baptism residences, 33 match a parish townland exactly, 44 are near spellings (Mullinasole for Mullanasole, Cornullin for Cormullin, Glasbolly for Glasbolie, Ballymagroarty for Ballymagrorty) and 19 are unmatched. Of the 78 marriage residences (R, PR and WR), 14 match, 36 are near, 20 are unmatched and 6 are unreadable. The clerk's own spellings are consistent and differ from Logainm's in a regular way, so near is the normal result and a variant list would settle most of them. The commonest unmatched names are Bradley and Trower's Mountain (6 each), Ballycolone (4) and Drumennellen (3). Several unmatched names look like misreadings of listed townlands and are worth a second look at the crop (Lashey, Ought, Pulneveny, Lignonagh, Loughnadrogher, Cruckbawn, Kildomy). Whether Bradley and Trower's Mountain are townlands, sub-townland names or places in a neighbouring parish needs the user's local knowledge.

The marriage register ranges per NLI are page 4 (Aug 1866 to Feb 1867) followed directly by page 5 (Oct 1867 to Jun 1868), so entries 14 to 26 are not on the film. They are not missing from our set.

### Aliases verified (7 Dec 2026)

The user agreed the near spellings, and 18 are now verified aliases: Mullinasole and Mullynasoly (Mullanasole), Cornullin (Cormullin), Glasbolly (Glasbolie), Ballymagroarty (Ballymagrorty), Inisfad (Inishfad), Drumcroil (Drumnacroil), Drumosk (Drumoske), Roscully and Roscilly (Rossilly), Birragh (Birra), Aghadoey (Aghadowey), Rafragan (Rathfragan), Kilgoul (Kilgole), Greagh (Greaghs), Drimholme (Drumhome), Lashey (Laghy) and Ballycolone (Ballykillowen, where Logainm 14133 lists the historical form Ballycollone, 1775). Rerun on the 174 residences read so far this leaves 27 near matches, all ambiguous between several townlands (Tummon, Raneny, Ballynakillen, Carrickbrone, Drumanul and others), and 35 unmatched. Those wait for the user.

### Residence review file

The residence check for the marriages is committed as `data/processed/places/drumhome_marriages_place_review.csv`: one row per residence as read (field R, PR or WR), with a `doubtful` flag where the reading carries `[?]`, the match status and the candidate townlands. It is generated, never edited by hand; rebuild it after each batch of readings with `python tools/register_places_check.py marriages --out data/processed/places/drumhome_marriages_place_review.csv`. The user's decisions on places go in the aliases file and the raw rows' adjudication, not in this file.

### Marriage images 5 to 9 (8 Dec 2026)

Entries 27 to 91 (27 Oct 1867 to 21 Feb 1871), 13 entries per spread, read from native-size crops in the marriage profile set out above (bands of three or four entries, five column groups, row lines found from a darkness profile). Native sizes are 6744 x 4128 to 6792 x 4152. Image 9 is the cleanest; image 6 is the worst, with entries 42 and 43 faded on the left page beyond reading even with a stronger contrast setting, and entry 56 on image 7 is faint and in a different hand. Findings:

- Entry numbers run on without a break from 27 to 91 across the year ends, and the heading year changes each spread (1867-68, 1868-69, 1869-70, 1870, 1870-71). Several numbers are written over other figures (53, 54, 55, 62, 75, 76); keys follow the sequence.
- Officiants: Joannes Ward P.chus on most rows; the curate Joannes Collins Vic. at entries 66, 68, 78 and 81, and probably 56 and 60.
- Banns notes sometimes name the dispensing priest of another parish: the Bishop of Raphoe (27), Pettigoe (37, 54, 61), Elphin (39), Donegal (68), and a Rev. D. Spencer (82, 88). These names are uncertain readings.
- Remarks include widowers (Sponsus viduus fuit, often), a groom twice widowed (29) and a soldier of the 23rd Royal Welsh Fusiliers (30).
- Internal links that support readings: the same parents recur for siblings or the same family at 44 and 57 (Cassidy), 54 and 62 (Magee of Tully), 70 and 76 (Gallagher), 78 and 79 (Gallagher and Bell), 79 and 82 (Mulhartagh), 67 and 86 (Doherty and Ireland), and 51 and 91 (Kelly of Drummanus). Entries 55 and 87 have the same parents, Robertus and Maria Trower, but the surname reads Beatty at 55 and Barthy at 87; left for review.
- Witnesses are often a recently married couple (74 at 76, 75 at 77) or the same pair over several entries (Gulielmus Ward and Catherina McCay of the Parochial House, 68, 69, 73).
- Uncertain marks: 376 `[?]` and 5 `[illegible]` across the 65 rows, from first reading only. A second reader is still needed.

Residence check after reading: of the 334 marriage residences now held (R, PR and WR), 155 match a parish townland, 23 are verified aliases, 77 are near, 1 is ambiguous (Carrick), 9 are places known outside the parish (Drumgowan, Donegal, Milltown, Garvanagh, Meenacally), 13 are not read and 111 unmatched. A second look with the candidates in mind settled Drummanus (91, and probably 51), Tullyearl (85, possible), Tobernahoory (57) and Rafragan (59). The clerk writes Lisminton, kept as written. The commonest names still waiting for the user are Trower's Mountain (20), Glentown (12), Oughtt or Olight (8), Tummon (10), Tully (7), Shanagh or Shannagh (7), Ballymacarrick (6), Mullanacolle (5, possibly Mullanasole) and Ardahin (4). Several residences are clearly outside the parish (Sligo, Ballyshannon, Enniskillen, Kilkenny[?], Fivemiletown[?], and Clogher written beside a place at 61).

### Marriage image 10 (8 Dec 2026)

Entries 92 to 104 (16 Apr to 22 Nov 1871), the same layout and method as images 5 to 9; native size 6696 x 4296. Entries 98 and 100 are faded on the left page beyond reading even with a stronger contrast setting (only witnesses and dates read); entry 95 is faint. Findings:

- Entry 93 is written as 13. The bride's forename is written Nappy and kept as written.
- More family links: entry 92 is a third child of Patricius Doherty and Isabella Ireland of Dromore (67, 86); entry 93's bride has the same parents as the bride at 78 (Patricius McIntyre and Isabella Kelly of Foyagh), which gives McIntyre for the father unread at 78; the witnesses at 99 are the couple married at 87 (Barthy and Shiel); entry 103's groom has the same parents as the bride at 84 (Michael O'Donnell and Sara Langan).
- The curate Joannes Collins officiates at 94. Banns dispensed by Daly (92, 93) and Spencer (102), both uncertain.
- Residence check on these 13 rows: 40 in the parish, 2 verified aliases, 10 near, 17 unmatched, 8 not read. A second look gave Tullyearl at 100 (written Tullyearl or Tullycarl), and possibly Oughtnadrin for Aghnadrin (94), Carrickbreeny for Carrickbrahone (102) and Raneany for Rannyhoe Uplands (101). New names outside the list: Bradley, Bridgetown, Brickbaun, Buncrana[?] and Keelogs (Inver).

### Marriage images 11 and 12 (9 Dec 2026)

Entries 105 to 130 (30 Nov 1871 to Mar 1873), 13 entries per spread, same layout and method as images 5 to 10. Native sizes are 6792 x 4224 (image 11) and 6768 x 4296 (image 12). Both images are legible apart from the faint entry 115, and the right page of image 12 darkens at the binding. Findings:

- Headings read 1871-2 (image 11) and 1872-3 (image 12), with 1873 written beside entry 122. Entry numbers continue without a break from 104.
- Curate Joannes Collins officiates at entries 105 and 114; Joannes Ward P.chus on the rest.
- Banns notes name priests of other parishes: Pettigoe (107, 108, 111), Donegal (116), All Saints (117), and uncertain readings of Spencer, Mulreany and a Rev. R. Madden with a V.G. mark (126).
- Family links: the groom at 106 and the bride at 130 have the same parents (Patricius Kerr and Margarita Brodbin of Cornullin); the groom at 118 is a Mulhartagh, whose sister married at 105; the Tunney entries 119, 127 and 128 share forenames and may be related.
- Entry 116 is a Donegal parish couple and entry 117 a Bundoran (written Bundrain) groom from All Saints parish, both outside the Drumhome townland list.
- Uncertain readings are concentrated in the surnames and residences of entries 108, 111, 112, 115 and 129, which are the best candidates for a companion reading.
- Residence check on these 26 rows: of 156 residences, 37 are in the parish, 26 verified aliases, 22 near, 1 ambiguous, 66 unmatched, 2 known elsewhere and 1 not read. Trower's Mountain, Oughtt, Pulmeney, Ardahin, Carnmore and Bradley are the commonest names waiting for a decision.

### Marriage image 13 (10 Dec 2026)

Entries 131 to 143 (11 May 1873 to 8 May 1874), 13 entries, same layout and method as the earlier images; native size 6768 x 4200. The heading reads 1873-74, with 1874 written beside entry 137. Findings:

- The officiant changes from Joannes Ward P.chus to Hugo McFadden P.P. on every entry, and the banns notes follow a new short form ("In 3bus bannis dispensatum fuit a Hugone McFadden P.P."). The profile's marriage notes on the priest apply to entries 1 to 130 only.
- There is a gap from 28 Mar 1873 (entry 130) to 11 May 1873 (entry 131) with consecutive numbers, so no entries are missing.
- Entry 135 is faint and mostly unread on the left page. Entries 139 and 140 have residences that need a second look.
- Family links by name: the bride at 138 is a Devenny of Cornullin, as at 106; Brodbin recurs at 141, 106 and 130; the McGrane bride at 136 and 143 both give Moneymore[?]; the bride at 140 is a McCadden of Tully, daughter of Jacobus McCadden and Grace McGee[?].
- Residence check on these 13 rows: of 78 residences, 35 are in the parish, 11 verified aliases, 11 near, 3 near elsewhere, 17 unmatched and 1 not read. Pettigo and Co. Leitrim[?] are outside the parish.

### Marriage images 14 and 15 (10 Dec 2026)

Entries 144 to 169 (27 Jul 1874 to 24 May 1876), 13 entries per spread, same layout and method as image 13. Native sizes are 6792 x 4272 (image 14) and 6816 x 4224 (image 15). Headings read 1874-75 and 1875-76. Findings:

- Hugo McFadden P.P. officiates throughout, except entry 168 (the curate Franciscus Gallagher). The banns note is shorter again, and from entry 144 to 155 it carries a short phrase after "pro" that is not read (probably a form of promulgatio).
- Dates run on without a gap from entry 156 (2 May 1875) to 157 (6 May 1875). Entries 157 to 161 are May to Nov 1875, then 1876 is written below the date of entry 161 and entries 162 to 169 are Jan to May 1876. Entries 158 and 159 are out of date order (19 May before 16 May).
- Entry 156 is very faint on the left page, and entries 147, 149, 157 are faint in the witness columns.
- Family links: Walsh of Glasbolly at 150, 151, 159; Langan of Rockhill at 152 and 163; Mullen and Cleary parents of the bride at 166 and the groom at 167 (siblings); Tunney at 155, 165, 169; Trower at 148, 157, 169 (with the groom of DRH-M-p011-r113 as the bride's father at 169).
- Residence check on these 26 rows: of 156 residences, 38 are in the parish, 31 verified aliases, 35 near, 5 ambiguous, 38 unmatched, 2 known elsewhere, 2 near elsewhere and 5 not read. Brady (10), Trower's Mountain, Ardaling, Glentown and Drumond are the commonest names waiting for a decision.

## Civil cross-check: marriage images 4 to 6 (11 Oct to 24 Nov 1868)

A certified GRO copy of the Laghey registrar's district marriage register, St Brigid's Ballintra, 1868, entries 26 to 29 (image 08217636, page 63), was supplied by the user on 10 Dec 2026 and loaded as civil rows `CIV-M-laghey-1868-026` to `029` (batch B-2026-12-10-01, `image_read`). It covers the four parish rows DRH-M-p006-r43 to r46.

- All four entries match a parish row by date, names and witnesses. The civil register uses English forenames where the parish register uses Latin ones (Owen for Eugenius, Daniel for Dionysius, Margaret for Margarita).
- Trowers Mountain is written as the residence of both parties in civil entry 28 (Daniel Gettins and Margaret Trower), the same couple as DRH-M-p006-r45. So the locality name appears in two independent sources. It is not a Logainm townland and is not added to the place aliases. The user's approach is to find corroborating sources for the individuals that allow the locality to be resolved to a townland. Census checks so far (Laghy DED, 1901 to 1926) place the distinctive surnames Gettins, Bartley and McCafferty at Carrick Upper and Lower Bar, with some Smith, McGrory and Kildea at Carrick East or West. This is moderate support only.
- Differences from the parish readings, held open and left as read in the raw file: civil bride Mary where r43 reads Anna; civil residences Ardnagallagh and Ballintra where r43 residences are unreadable; civil groom's father Bryan Timmony where r44 reads Eduardi Timony; civil bride Winifred where r44's forename is unclear; civil bride Catherine where r46 reads Joanna[?].
- The civil record for r43 gives the couple's residences as Ardnagallagh and Ballintra, while the parish witness residences read Trower's Mountain and Dromore. Not resolved.

## First steps

1. Continue page by page with the next baptism images and the remaining marriage images, then put the open `[?]` readings that matter to a companion (see the protocol above), starting with those the user cannot settle himself.
2. Read a sample of pages to fill in layout, clerk conventions and date conventions above.
3. Decide the key prefix and file locations.
4. Add townlands to the dictionary only as they turn up, noting the source of each addition.
5. Then begin stage 1 transcription, baptisms first, as for Tawnawilly.
