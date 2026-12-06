# Image-only source method

Repo location: `docs/methods/image-only-source-method.md`

A reusable method for any source that exists only as page images: parish registers, estate rentals and ledgers, estate maps, school registers and similar. It was built from the Tawnawilly parish register work and the Druminnin estate map work.

Each source gets its own profile in `docs/methods/source-profiles/`. The profile records what is unique about that source. This file holds what stays the same.

## 1. Core principles

1. **Evidence layer first.** Capture exactly what the clerk wrote, as close to the exact characters as possible. No normalising, no parsing, no role assignment at this stage.
2. **Interpretation is a separate layer.** Normalised names, places and dates are derived from the raw layer and can be regenerated as readings improve. Normalisation and interpretation never overwrite the raw string.
3. **Every interpreted row carries its reasoning.** Each row holds the raw string, an independent second reading, and a comment explaining why the interpretation was made. The raw string is always retrievable and the interpretation carries its reasoning.
4. **Trace everything to an image.** Each record has a stable key built from source, page and record number, so any claim can be checked against the page.
5. **Do not guess; generate candidates with evidence.** For each doubtful reading, list the candidate readings and the evidence for each. Record which evidence was used, to avoid circular reasoning (for example, do not use the census to read a name and then cite the census as confirmation).
6. **Confidence is graded.** Certain, probable or possible, growing as agreeing evidence accumulates. Lower-confidence material may be used in a story if the wording says so, for example "possible".
7. **Hold discrepancies open.** Small date and name differences from manual recording are expected. Note them and leave them unresolved rather than speculate.
8. **Local knowledge is evidence.** Local knowledge of Donegal names and places can settle readings, but it is recorded as such in the comment.
9. **Oral tradition is a lead, not proof.** It never upgrades a claim without a specific documentary source.

## 2. Standing rules

- Lower, Middle and Upper in townland names are almost always distinct places. They are never merged or treated as variants of each other.
- Irish spelling was not fixed, and many families were Irish speaking and mostly illiterate in the 1800s. Spelling variation within one family is expected, not an error. A verified variant family goes on one plate in the surname reference.
- Surname and given-name variants use the existing repo files `data/reference/surname_variants.csv` and `data/reference/given_name_variants.csv`. Do not create new variant files per source.
- Logainm is the authority for place spelling, but townlands have variants, so record the form as written alongside the Logainm form.
- Do not smooth incomers into common local names. If a name is unfamiliar locally, keep it as a proposed reading backed by whatever links exist, and say so.
- Where a page carries a date in its text, the text date is authoritative over the filename.
- Sources with no known provenance (for example an undocumented hand-drawn map) are a guide only and cannot be cited. Any interpretation that rests on one must say so.
- Death records are the least reliable source for estimating birth years. Census data, civil birth records and multiple corroborating returns take precedence.
- Age drift across census returns is expected for people born before 1864, when systematic birth registration began.

## 3. Workflow

1. **Scope.** Identify the source, the pages supplied and any pages missing. Fill in the source profile (section 5) before transcribing anything.
2. **Stage 1: raw transcription.** One string per entry, with a bar (`|`) between printed columns. Keep the schema simple and atomic.
3. **Second independent reading.** A different reader, human or model, transcribes the same pages without seeing the first. Where the two disagree, the disagreement is listed.
4. **Adjudicate.** Disagreements are reviewed and ruled on. Rulings are applied back to the raw layer. A corrections log records every change and its basis. Hints from either reader are hints only.
5. **Open-issue crops.** Keep image crops of every unresolved reading so review is quick.
6. **Stage 2: interpretation.** Normalised surname, forename, townland and date, with basis, confidence and a comment, using the evidence hierarchy below.
7. **Cross-links.** Link records to each other and to census, civil and map evidence. Each external source needs its own stage 1 capture before it is used.
8. **Hand-off.** Update the repo files and schema file, and leave a short handoff note for the next session.

## 3A. Transcription protocol for images

Tested on Drumhome baptism page 4 (see the Drumhome profile): reading from native-size row crops cut the number of uncertain marks from 59 to 26 across the 16 rows and corrected several names that the first reading had got wrong. A reading from a reduced overview is a draft, not a first reading.

1. **Use the highest-resolution file.** Check the pixel size of the file and note it in the profile. An overview image shown on screen is often a third of the native size or less. Work from the original download, never a screenshot or thumbnail.
2. **Overview first.** Look at the whole page once for layout, columns, tears, stains and the page heading, then stop reading from it.
3. **Find the ruled lines and cut along them.** Locate the printed row lines (a row-darkness profile finds them) and cut one crop per band of three or four rows, aligned to the lines. Fixed pixel bands cut rows in half and are not used.
4. **Cut one crop per column group.** Group the columns so that each crop carries related fields at a legible size (for example names, dates and parents, the right-page date and priest, sponsors and remarks). Give any column that sits next to a binding shadow or tear its own crop with a generous margin on that side, because the first digit of a date is easily lost there.
5. **Enhance lightly.** Autocontrast on grayscale is usually enough. Apply it to the crop only, keep the original untouched, and do not sharpen or threshold, since that invents strokes.
6. **Compare letterforms and repeat names.** Read an unclear letter against the same letter and the same name elsewhere on the page and in the register before choosing a reading. Record the evidence in the comment.
7. **Mark doubt honestly.** Use `[?]` after the doubtful word or figure, `[illegible]`, `[torn]`, `[struck: ...]`, `[blank]` or `[not read]`. Never fill a gap from sequence or from another source in the reading string. A value inferred from sequence (such as an entry number) goes in the comment.
8. **Save the crops that matter.** Keep the crop for every `[?]` and every disagreement, named by `row_id`, so an adjudicator sees what the reader saw. Crops are working files and stay out of the repo unless the licence allows them.
9. **Second reader works blind.** The second reader cuts and reads their own crops without seeing the first reading, then differences are adjudicated as in section 3.
10. **Final checks.** Entry numbers run in sequence, dates run in order, a baptism date is not earlier than the birth date, a marriage date is not earlier than the banns, and repeated names are spelled consistently or the difference is noted.

Record the reading method in the `comment` (for example "read from native-size row crops") so rows read from an overview can be told apart and re-read later.

## 4. Evidence hierarchy for interpretation

Adjust the order per source, and record in the comment which evidence was actually used.

1. Reference dictionaries: surname, given name and townland lists, and Logainm.
2. Internal evidence from the source itself: the same couple, siblings, repeat sponsors or witnesses, neighbours on the same page, the clerk's habits elsewhere in the volume.
3. Census returns (1901, 1911, 1926) and civil records, each handled as a separate source.
4. Maps, rentals and valuation records for place and holding evidence.
5. Local knowledge.

## 5. Source profile template

Copy this table into a new file in `docs/methods/source-profiles/` for each new source and fill it in before transcription begins.

| Question | Answer |
|---|---|
| Source name and holder | |
| Reference number and image address pattern | |
| Date range and pages supplied | |
| Pages missing or not supplied | |
| Unit of record (event, person, holding, parcel) | |
| Page layout and printed columns | |
| Hand and clerk conventions (ditto marks, abbreviations, struck text, marginal notes) | |
| Date conventions (text date versus filename date, out-of-sequence entries) | |
| What the source can prove, and what it cannot | |
| Corroborating sources, in order of use | |
| Known risks (binding loss, faded ink, gaps, missing pages) | |
| Key format | |
| Schema differences from the register template | |
| Position in the source hierarchy | |
| Repo location of raw and normalised files | |

## 6. Expected differences by source type

- **Parish registers:** the unit is an event, and baptisms and marriages go in separate files. See the Tawnawilly profile for a worked example.
- **School registers:** the unit is a pupil, not an event. Expect admission and leaving dates, age or date of birth, parent or guardian, occupation and address. Useful for placing a household in a townland between censuses. Check whether the register uses the name the family used or the formal form.
- **Estate rentals and ledgers:** the unit is a holding or tenant. Dates often sit in the page text. Tenant names may be in an anglicised or garbled form, so variant handling matters more.
- **Estate maps:** the unit is a parcel or a name on the map. They need spatial anchors and a comparison source such as Griffith's. Check provenance before citing.
- **Other likely sources:** valuation books, tithe applotments, church collection lists and similar. Start from the profile questions in section 5.

## 7. Open questions

- The exact column set for the normalised layer will vary by source. Where a new source needs columns the Tawnawilly schema lacks, record the difference in the profile rather than changing the template.
- Whether a person-level file is built across sources, linking the same individual between register, census and civil records, is not yet decided.
