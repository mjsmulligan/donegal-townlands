# Image-only source method

Repo location: `docs/methods/image-only-source-method.md`

A reusable method for any source that exists only as page images: parish registers, estate rentals and ledgers, estate maps, school registers and similar. It was built from the Tawnawilly parish register work and the Druminnin estate map work.

Each source gets its own profile in `docs/methods/source-profiles/`. The profile records what is unique about that source. This file holds what stays the same.

The name describes the source, which exists only as images. It does not describe the reading. Reading is context-aware from the first entry: personal-name and geographical context are prepared before transcription and stay available to every reader (section 3D). There is no image-only first pass followed by a contextual check. The image is still the primary evidence for what the record says. The file keeps its name, because it describes the kind of source and many documents and tools cite it.

## 1. Core principles

1. **Evidence layer first.** Capture exactly what the clerk wrote, as close to the exact characters as possible. No normalising, no parsing, no role assignment at this stage.
2. **Interpretation is a separate layer.** Normalised names, places and dates are derived from the raw layer and can be regenerated as readings improve. Normalisation and interpretation never overwrite the raw string.
3. **Every interpreted row carries its reasoning.** Each row holds the raw string, any companion reading (section 3B), and a comment explaining why a reading or interpretation was made. The raw string is always retrievable and every reading or correction has an identifiable evidential basis.
4. **Trace everything to an image.** Each record has a stable key built from source, page and record number, so any claim can be checked against the page.
5. **Do not guess; generate candidates with evidence.** For each doubtful reading, list the candidate readings and the evidence for each. Record which evidence was used, to avoid circular reasoning (for example, do not use the census to read a name and then cite the census as confirmation).
6. **Confidence is graded.** Certain, probable or possible, growing as agreeing evidence accumulates. Lower-confidence material may be used in a story if the wording says so, for example "possible".
7. **Hold discrepancies open.** Small date and name differences from manual recording are expected. Note them and leave them unresolved rather than speculate.
8. **Local knowledge is evidence.** Local knowledge of Donegal names and places can settle readings, but it is recorded as such in the comment.
9. **Oral tradition is a lead, not proof.** It never upgrades a claim without a specific documentary source.
10. **What is seen and what is inferred are kept apart.** A palaeographic observation (the letter forms, the pen strokes on the page), a contextual clue (the same name elsewhere in the source, the structure of the entry) and local knowledge are different kinds of evidence, and the record says which one a reading rests on.
11. **Disagreements stay open until resolved.** A plausible suggestion, from either reader, is not an accepted reading until it has been reviewed and the reason recorded.
12. **Context comes before reading.** Personal-name context and geographical context are prepared before transcription begins and remain available to the primary and companion readers throughout. They apply to every entry, not only difficult ones. They help recognise plausible names and places and understand what the hand supports. They never replace the image, and context-assisted readings are flagged so they cannot later count as independent confirmation (section 3D).

**Civil register images.** Every civil birth, marriage and death entry read from a supplied page is cropped to that one entry and added to `docs/media/sources/civil-registers/` as `civil-<kind>-<image_id>-<entry_no>.jpg` in the same batch as its row. Whole pages are not committed. `python tools/validate.py` checks this. Pages read before the rule, whose images are still wanted, are listed in `data/reference/civil_image_backlog.csv`; a page leaves that list when its crops are added, and no new page is added to it.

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

1. **Scope and context.** Identify the source, the pages supplied and any pages missing. Fill in the source profile (section 5) before transcribing anything. Prepare the personal-name and geographical context for the pages (section 3D). If it cannot be prepared, pause the affected material and record why.
2. **Stage 1: primary reading.** Read with that context to hand. One string per entry, with a bar (`|`) between printed columns, or the profile's own record format. Keep the schema simple and atomic. The primary reader marks doubt with the source's doubt markers and writes a short question for each material uncertainty where a second opinion would help (section 3B).
3. **Companion reading, where needed.** A companion, human or model, is shown the primary reading, the image crop, the question and the same context, and gives their own judgement with reasons (section 3B). Clear entries need no companion.
4. **Resolution.** The primary reader reviews the companion's response and records the outcome and its basis. Rulings are applied to the raw layer only through the resolution columns, so the original reading and the reason for any change are kept. A third opinion is sought only for a material disagreement that is worth escalating. For a register baptism or marriage, the matching civil record is checked whether or not the reading changes (`tools/register_cross_check.py` for Tawnawilly). Before any stored reading is changed, the records already held about that event are consulted and any difference is cited; context and a fresh reading do not by themselves displace an earlier reading without a stated reason.
5. **Open-issue crops.** Keep image crops of every unresolved reading so review is quick.
6. **Stage 2: interpretation.** Normalised surname, forename, townland and date, with basis, confidence and a comment, using the evidence hierarchy below.
7. **Cross-links.** Link records to each other and to census, civil and map evidence. Each external source needs its own stage 1 capture before it is used.
8. **Hand-off.** Update the repo files and schema file, and leave a short handoff note for the next session.

## 3A. Transcription protocol belongs to the source

How to get the best reading depends on the images: their resolution, contrast, ruling, hand, damage and layout. A parish register, an estate rental and an estate map need different handling, and even two registers differ. So the method does not fix the steps. Each source profile records its own transcription protocol, written after a test on a sample page, and a reader follows the profile.

What every profile's protocol covers:

- **Image to read from.** The highest-resolution file available, its pixel size, and what not to use (screenshots, thumbnails, overviews).
- **How the page is cut.** Whether the page is cropped, along what lines (printed rules, row bands, column groups, parcels), at what size, and any area that needs extra margin or its own crop.
- **Enhancement allowed.** What may be done to a working copy, and that originals stay untouched and nothing is sharpened or thresholded so far that it invents strokes.
- **Known trouble spots.** Binding shadow, tears, fading, ink bleed, marginal marks that are not the clerk's, and how to record each.
- **Doubt markers.** The markers the source's reading strings use, and the rule that gaps are never filled from sequence or another source inside the reading.
- **Context to prepare.** The personal-name and geographical context the profile has ready before any page is read, with the commands or files that supply it (section 3D). Both kinds are required.
- **Reference check.** Where the source's names come from a finite known list (the townlands of a parish, the surnames of an area), the profile names the list and how readings are checked against it. The list is part of the context to hand while reading. A check flags and suggests, it never rewrites a reading, and a name that is not on the list is kept as written, since it may be a local name, an incomer or another parish.
- **Evidence kept.** Which crops or notes are saved for doubtful readings, and where.
- **Companion reading.** How a companion is given the crop, the primary reading, the question and the context for this source (which crop set, what layout or hand notes they need from the profile), following section 3B.
- **Source-specific checks.** Sequence and date checks that fit the source.
- **Test result.** The page tested, the method compared, and what it showed, so the protocol is shown to earn its place.

A profile that has not yet been tested says so, and readings made without a recorded protocol are noted in the comment so they can be re-read later.

## 3B. Companion reading

Companion reading is the only second-reading process. The companion is like an experienced reader whom the primary reader calls over for a second opinion on a hard passage: they see the primary reading and the question, look at the original image, and say what they read there and why. The change from the earlier method is in the review relationship, not in the evidential standard (section 1 still applies in full).

Blind independent transcription, where a second reader transcribes whole pages without seeing the first reading, is not part of this method. It proved too costly for what it added. There is no option or requirement for further blind readings. Blind readings already made (Tawnawilly) are kept as they are and described as the earlier method (section 3C).

### Stage 1: primary reading

The primary reader reads the original high-resolution image, following the source profile's protocol and with the context of section 3D to hand, and records:

- the transcription, with the source's doubt markers on uncertain words, letters or dates;
- the `row_id` (or other record key);
- a crop or image reference for each material uncertainty;
- a short question where a second opinion would help, for example "Is the father's surname Kelly or Hilley? First letter unclear."

The primary reading is the starting point, not an established answer.

### Stage 2: companion review

The companion is given:

- the original image, or the relevant high-resolution crop;
- the primary reading;
- the specific question or uncertainty;
- whatever the source profile says about the page layout, the hand and the clerk's conventions;
- the personal-name and geographical context prepared for the page (section 3D), including the candidate surnames and places for the question.

The companion looks at the image and gives their own judgement, assessing the handwriting independently. They do not simply endorse the primary reading. For each question they say whether they:

- agree with the primary reading;
- prefer another reading;
- think more than one reading is plausible;
- cannot settle the passage from the image.

Each material judgement has a short reason, for example the visible letter forms or pen strokes, the same clerk's writing elsewhere, the spacing or structure of the entry, the same name or phrase elsewhere in the source, or a convention recorded in the source profile. Context may inform the judgement as sections 3D and 4A allow, and the companion says whether it supports, weakens or does not affect the proposed reading. The companion says which parts of the reason are visible on the image and which are inferred from context (section 1, principle 10).

### Stage 3: resolution

The primary reader reviews the companion's response. The outcome is one of:

| Outcome | Meaning |
|---|---|
| Agreed | Both readers support the same reading |
| Primary retained | The primary reading stands, with the reason recorded |
| Companion preferred | The companion's reading is accepted, with the reason recorded |
| Revised reading | A third reading is adopted, with the reason recorded |
| Unresolved | The evidence does not justify a decision |

Agreement is not forced. Unresolved is a legitimate outcome, and the doubt marker and crop stay in place. Any change to the raw reading goes through the source's resolution columns, so the original reading and the reason for the change are kept (see the source's `SCHEMA.md`).

### Stage 4: third opinion, only when justified

A third reader is not routine. Use one only when the primary and companion readers disagree materially, or when both readings stay uncertain and a further opinion is likely to help. The third reader is given the image, the competing readings and the points of disagreement, and answers those points; they do not repeat the whole transcription. If the third opinion does not settle it, the reading stays unresolved.

### Proportionate review

How much review an entry gets depends on how hard it is to read and how much it matters to settle it. Two readers on every row is not the aim.

- **Single reader:** the reading is clear, or further review is not worth its cost.
- **Primary plus companion:** the normal approach for material uncertainties and difficult readings.
- **Third opinion:** only for a meaningful disagreement or an unresolved point worth escalating.

### Recording companion review

Each source's `SCHEMA.md` says how companion review is held in its files. For the parish registers the existing raw columns are used unchanged: `reading_1` is the primary reading, `reading_2` the companion reading, the `*_source` columns name each reader, the resolution columns record the outcome and its basis, and `comment` keeps the question, the companion's reasons and what was seen against what was inferred. A row with no companion review leaves the second-reading columns empty.

## 3C. Earlier method: blind independent reading (historical)

Tawnawilly, the first register in the repo, was read under an earlier method: a second reader (another model) transcribed every page without seeing the first reading, the two readings were compared row by row, and the disagreements were adjudicated. That record is kept as it is: the second readings in the Tawnawilly raw files are blind readings, not companion reviews, and the adjudications made on them stand. The method is described here only so that those files can be understood. It is not an option for new work. Re-reading under section 3B is how any later review of those pages is done.

## 3D. Context before reading

Transcription is context-aware from the first entry. A human transcriber who knows the area uses what they know about its families and places to read a hard hand, and the method gives every reader the same advantage. Context is not an aid kept for difficult entries and not a check made afterwards.

**Prepare before reading.** For the pages to be read, have to hand:

- Personal-name context. Surname frequency by townland and parish, and its spread across independent source types (census, Griffith's, parish registers, civil records), using `tools/surname_evidence.py` and `cross-source-surname-evidence.md`. Recognised surname and given-name variants (`data/reference/surname_variants.csv`, `data/reference/given_name_variants.csv`). Recurring families, relationships and names in the source and in neighbouring sources. Local and historical knowledge. Townland evidence is used in preference to county or parish figures wherever it exists.
- Geographical context. The registration district or parish and the civil parishes concerned, the townlands within them from the project place register (`data/processed/places/places.csv`) and Logainm, verified aliases and historical forms (`data/reference/place_aliases.csv`, `tools/place_match.py`), neighbouring parishes and places outside the immediate area where relevant, and local knowledge of the geography. `tools/place_context.py` assembles this pack from those files (townlands of the chosen parishes or nearest a townland, aliases, surnames held, towns, streets and identified outside places). No other place reference is created.

**Apply it while reading.** Context helps to recognise plausible names, to choose between candidate readings the handwriting supports, to interpret residences and to understand relationships. The safeguards stand:

- A candidate must have support in the visible handwriting. The image sets the candidates and context chooses among them.
- A familiar name or place is not imposed where the image does not support it, and an unfamiliar one is not rejected because the evidence does not hold it.
- Absence from the records does not show a reading is wrong.
- Evidence from a record does not confirm a reading of that record. Unreviewed material from the page or batch being read is excluded (`cross-source-surname-evidence.md`, section 5).

**Place transcription, identification and normalisation** are three stages and stay apart.

1. Transcription: the place as written, unchanged.
2. Identification: which real place it is, from Logainm, the place register, the aliases and the geography. A readable name can have an unresolved identity, and the reading is kept while identification stays open.
3. Normalisation: the link from an identified place to its canonical project identity.

**Unknown places.** A place that matches nothing in the register, the aliases or the place pack is not left alone. Before it is left unresolved the reader looks for candidates: first the sound-based leads from `tools/place_context.py` and `tools/surname_evidence.py`, then townlands.ie and logainm.ie (WebSearch or WebFetch, since the shell cannot reach them), looking in the neighbouring parishes by geography (Inver to the north west, for example). A candidate found this way is a lead and not an identification. It goes in `comment` labelled `Lookup:` with the source, the townland, its parish and electoral division, and what the strokes support, and it stays for the user's review. It becomes an alias or an `external_places.csv` row only after the user agrees it, and the place is recorded as written until then.

A residence is not always a townland. It can be a village, town, street, mountain, estate or another locality. Residents are not assumed to have lived inside the parish or district where the record was made, so places outside the immediate area remain candidates. A match is evidence for review, not a correction, and ambiguous or unmatched places are allowed to stay unresolved.

**Keep the provenance of context.** Record separately what is visible in the image, what other records support, what local or historical knowledge suggests and what is inferred from them together (section 4A labels). A reading that context helped settle is flagged as context-assisted in the source's comment field, and a context-assisted reading never counts as independent confirmation of the context that helped it.

**If context cannot be prepared**, because the evidence is missing, a tool is unavailable or the area is outside what is held, pause the affected material and record the limitation. Do not fall back to reading from the image alone.

Each source profile says how it prepares this context and which commands and files it uses.

## 4. Evidence hierarchy for interpretation

Adjust the order per source, and record in the comment which evidence was actually used.

1. Reference dictionaries: surname, given name and townland lists, and Logainm.
2. Internal evidence from the source itself: the same couple, siblings, repeat sponsors or witnesses, neighbours on the same page, the clerk's habits elsewhere in the volume.
3. Census returns (1901, 1911, 1926) and civil records, each handled as a separate source.
4. Maps, rentals and valuation records for place and holding evidence.
5. Local knowledge.

## 4A. Surname plausibility checks using census evidence

The shared approach, source order and circularity rules are in `cross-source-surname-evidence.md`. This section covers the census check.

When a surname reading is uncertain, census data may be used as contextual evidence to judge whether a proposed form is historically and geographically plausible, and to suggest alternatives that may not be obvious from the source alone.

Use the 1901, 1911 and 1926 returns held for the locality (`data/source/census/`), where they exist. Check the surname in its local and townland context rather than relying only on county-wide frequency. Consider the spelling variants already recorded in `data/reference/surname_variants.csv`, and distinguish an exact spelling from a plausible variant.

Safeguards:

- The evidence is prepared before reading and stays to hand (section 3D and `cross-source-surname-evidence.md`). A clear reading is transcribed as the image shows it and needs no comparison. In an ambiguous one, the image sets the candidates and context chooses only among readings the letters can support.
- Flag a reading that context settled as context-assisted, and do not count it as fresh support for that surname.
- Use census occurrences to generate or assess candidate readings, not to override what the strokes show.
- Record the census returns, locality and surname form consulted, and label this as census (contextual) evidence, separately from the visible letter forms.
- A surname's presence in the local census makes a reading more plausible. It does not prove the reading or identify the person in the source.
- A surname's absence from the census does not disprove it. The family may have moved, died, emigrated, been missed by the return, or used another spelling.
- Do not silently replace an unfamiliar surname with a common local one. Keep the alternatives and the uncertainty unless the handwriting and the combined evidence justify a resolution.
- Avoid circular reasoning: if census evidence helped generate a candidate, do not later present the same census occurrence as independent confirmation of it.

The comment or review record keeps these apart:

1. **Visible reading:** what the letters and strokes on the image support.
2. **Source context:** repetitions elsewhere in the source, including parents, siblings, sponsors and witnesses.
3. **Census context:** locally attested surname forms and their distribution.
4. **Local knowledge:** the researcher's knowledge of families and names in the area.

In a register `comment` these can be written as `Visible:`, `Register:`, `Census:`, `Local:` and `Lookup:` (a lead from townlands.ie or logainm.ie, see "Unknown places" in section 3D). Both the primary reader and the companion (section 3B) follow this section, and the companion says whether a census form only made a candidate plausible or whether the strokes support it.

Worked example, Drumhome baptism `DRH-B-p005-r28` (18 Nov 1866, Ballintra). The surname was first read Rain[?] at all four places in the entry: child, father and both sponsors. Local knowledge (the user) says Rain is not a surname of this locality and Quinn is. Rain is not in any census return held. Quinn is in Laghy DED, inside Drumhome parish, in 1901, 1911 and 1926. The register itself has Quinn on the same page at `DRH-B-p005-r32`, which shows the clerk's capital Q. Quinn is therefore a strong candidate, but the census and local knowledge generated it, so they cannot also confirm it. The reading changes only if the strokes allow Quinn when compared with the clerk's Q and R elsewhere. Until then the row keeps Rain[?], and the comment records the question and each kind of evidence under its label.

### Surname and townland screening

Families in this area, landholders above all, often stayed in one townland for generations. So a surname that the census or Griffith's holds for the same townland the entry gives is stronger support than the surname somewhere in the parish, and a surname held nowhere locally is worth a second look. `tools/register_surname_check.py` applies this to every register: it reads every person named in every entry, takes the townland the entry ties to that person, and puts each surname in one tier:

| Tier | Meaning |
|---|---|
| `townland` | Held for the same townland in a census return (1901, 1911, 1926) or the Griffith's index |
| `area` | Held in a DED of the register's civil parish, but not for that townland |
| `elsewhere` | Held only in DEDs outside the parish |
| `not_found` | Held nowhere in the files held: the review queue |

How to read the tiers:

- A tier is screening, not a reading. `townland` supports plausibility; it does not show what the clerk wrote, and `not_found` does not show that the reading is wrong. The image decides, as above.
- Only the same spelling, or a verified row of the surname dictionary, counts as a match. Similar spellings and proposed variants are listed in `near_forms` for the user's review and never move a surname up a tier.
- A townland counts only where the entry ties one to the person (baptism residence for the child and parents; R, PR and WR in a marriage) and the residence matches a townland or verified alias. Sponsors have none. When both the surname and the residence carry a doubt mark, a `townland` match leans on two readings at once and is weaker than it looks.
- The `coverage` column says when the townland's DED or part of the parish has no census held, or the residence was not matched to a townland. A weak tier there can mean missing data.
- The tool works on string spellings. It does not suggest letter-shape confusions (Rain for Quin, say): it raises the flag, and a reader looks at the strokes.
- The further an entry is from 1901, the weaker absence is. Griffith's is nearer to the early register years than the census is.

The tool is read-only and writes `data/processed/register_surname_check.csv` (not committed). A register is added to it by naming its civil parish in the tool.

Census evidence supplements the evidence hierarchy above. It does not override the original image or turn a plausible surname into a confirmed identification. In the parish register files census is still not a `resolution_basis` tag for the raw layer (register `SCHEMA.md`, section 6): a raw reading is resolved on the image, the hand, the register or local knowledge, with the census check recorded in `comment`. A spelling that only the census can settle goes to the stage 2 override file.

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
| Transcription protocol (see section 3A) | |
| Context to prepare before reading: personal-name and geographical, with commands and files (see section 3D) | |
| Place handling: transcription, identification and normalisation, and which places can stay unresolved (see section 3D) | |
| Key format | |
| Schema differences from the register template | |
| Position in the source hierarchy | |
| Repo location of raw and normalised files | |

## 6. Expected differences by source type

- **Parish registers:** the unit is an event, and baptisms and marriages go in separate files. See the Tawnawilly profile for a worked example.
- **School registers:** the unit is a pupil, not an event. Expect admission and leaving dates, age or date of birth, parent or guardian, occupation and address. Useful for placing a household in a townland between censuses. Check whether the register uses the name the family used or the formal form.
- **Estate rentals and ledgers:** the unit is a holding or tenant. Dates often sit in the page text. Tenant names may be in an anglicised or garbled form, so variant handling matters more.
- **Estate maps:** the unit is a parcel or a name on the map. They need spatial anchors and a comparison source such as Griffith's. Check provenance before citing.
- **Civil registers:** the unit is an event, one entry per row, and the readings are cell values. See `civil-birth-register.md` and `civil-marriage-register.md` for worked profiles that prepare context before reading.
- **Other likely sources:** valuation books, tithe applotments, church collection lists and similar. Start from the profile questions in section 5.

## 7. Open questions

- The exact column set for the normalised layer will vary by source. Where a new source needs columns the Tawnawilly schema lacks, record the difference in the profile rather than changing the template.
- Whether a person-level file is built across sources, linking the same individual between register, census and civil records, is not yet decided.
