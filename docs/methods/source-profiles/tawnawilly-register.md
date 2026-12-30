# Source profile: Tawnawilly parish register

Repo location: `docs/methods/source-profiles/tawnawilly-register.md`

Follows the template in `docs/methods/image-only-source-method.md`. Written as a worked example, and as the baseline for other parish registers such as Drumhome.

| Question | Answer |
|---|---|
| Source name and holder | Tawnawilly (Raphoe) parish register, National Library of Ireland |
| Reference number and image address pattern | Microfilm 04599/04. Images at `https://registers.nli.ie/pages/vtls000631954_0NN`, where NN is the page number, for example 043 |
| Date range and pages supplied | Baptisms 1872 to 1881 on pp 4 to 36. Marriages 1873 to 1881 on pp 37 to 43 |
| Pages missing or not supplied | pp 44 and 45 were never supplied |
| Unit of record | An event: one baptism or one marriage per row |
| Page layout and printed columns | Printed columns, one entry per row. Baptisms and marriages are kept in two separate files |
| Hand and clerk conventions | "Do." means the same surname as the first person named in the group. The clerk's own record numbering is followed, with extras suffixed (for example 103b) or prefixed B_ or U_. The priest is recorded as written. If there is no signature the field stays empty with a note. Struck surnames and marginal notes occur and are noted |
| Date conventions | Some entries are out of sequence. Dates can be lost in the binding. Record as written, then note the doubt |
| What the source can prove | That a baptism or marriage was recorded on the page, with the names, townlands, sponsors and witnesses as the clerk heard and wrote them |
| What the source cannot prove | Correct spelling. Names are the clerk's rendering, so surname and townland spellings need interpretation. Legal identity of parties is not established by the register alone |
| Corroborating sources, in order of use | Surname and townland dictionaries, then internal links (same couple, siblings, repeat sponsors, marriage witnesses who reappear as baptism sponsors), then 1901, 1911 and 1926 census, then civil records (stage 2 only, each captured as its own source), then local knowledge |
| Known risks | Text lost in the binding, struck surnames, out-of-sequence dates, readers disagreeing on faded or cramped hands, unfamiliar incomer surnames being wrongly smoothed into local names |
| Transcription protocol | Not recorded. The Tawnawilly pages were read before a protocol existed, under the earlier method of a blind independent second reading by another reader followed by adjudication (method section 3C). If pages are re-read, test and record a protocol for these images first (method section 3A), and use companion reading (method section 3B) for any second opinion |
| Key format | Page plus record number, because record numbers repeat across pages. Example: `TAW-B-p015-r180` for a baptism on page 15, record 180 |
| Schema differences from the register template | None. This is the template. Raw reading is one string per entry with `|` between printed columns. Normalised file holds one row per entry plus the raw string, the second reading as a single string, and a comment note |
| Position in the source hierarchy | Primary record of the event, but the spelling layer is interpretive. Civil and census evidence take precedence where they conflict on dates |
| Repo location | Raw files under `data/source/nli_parish/tawnawilly/` with `SCHEMA.md`. Normalised file is derived from raw and regenerated as transcription improves |

## Re-reading protocol (from 2026-12-29)

Tested on marriage pages 37 to 40.

- **Image.** The full-resolution page in `data/source/nli_parish/tawnawilly/images/`, never an overview. The 700 px entry images in `docs/media/` are for display, not for deciding a reading.
- **Cut.** By column, each column in two overlapping halves (marriages), or one entry (baptisms). Make a wider crop where a date or signature is clipped.
- **Enhancement.** Greyscale and autocontrast on the crop only. Originals untouched.
- **Context first.** Both kinds of method section 3D: parish surname counts from `tools/surname_evidence.py` with the register being read left out, the variant families, and the place pack from `tools/place_context.py Donegal`.
- **Fresh read, then compare.** The reader does not see the stored strings. Each difference that matters is checked on the crop before anything changes.
- **Record.** Changes go in `resolved_reading` with `resolution_basis` `image`. `reading_1` and `reading_2` are never overwritten.

### Civil record check (every baptism and marriage)

`python tools/register_cross_check.py` matches baptisms to civil births (place) and marriages to civil marriages (date, surnames, witnesses). It reads only.

- Run it for every entry on a page after the fresh read and before anything is committed, whether or not a reading changes: `python tools/register_cross_check.py <row_id> ...`.
- A re-read row with a civil match cites the civil row ID in `comment` or `resolution_note`, saying whether it agrees or what differs. A test fails otherwise.
- A difference does not rewrite the register string. It is recorded, and any townland taken from the civil record goes in `overrides.csv`.
- No match only means that none is held. Say nothing more than that.

### Before a stored reading is changed

All of these, for every change to a name, townland or date:

1. **Cross-source check.** Run the civil record check above for the baptism or marriage, and search the civil, census and Griffith's files for the person and the written place. A match that says something different is cited by its row ID in `comment`.
2. **Compare the hand.** For a townland, look at another entry by the same clerk where the old reading and the new one are written out.
3. **Give the reason.** `resolution_note` names every earlier reading and says why the new one is better. "Re-read from the entry image" alone is not a reason.
4. **Weigh a third reading.** A value that matches neither earlier reading needs a visible comparison in the note. Without one it carries `[?]` and the stored reading stays.
5. **Leave the user's rulings.** A row with `resolution_by` `user` is not changed. The proposed reading goes to the user.
6. **Do not lose a link silently.** If a change would turn a linked townland into an unmapped one, either record other evidence for the link in `overrides.csv` or ask the user before committing.

The register string says what is written. A townland known from another record goes in `overrides.csv`, citing that record, and never replaces the written word. A `status` of `agreed` does not show that the two readings matched on the townland, so compare both strings.

## How it was run (earlier method, historical)

This is a record of how the Tawnawilly transcription was made in November 2026, under the earlier blind independent reading method. It is not the method for new work: future re-reading of these pages, and every new source, uses companion reading (method section 3B). The second readings and adjudications below stand as they were made, and are not companion reviews.

1. Stage 1 raw transcription of baptisms and marriages from the page images.
2. A second independent (blind) reading of every page by another model, compared row by row against the first.
3. Disagreements reviewed and ruled on in a judgements file. Clear rulings (accepted ours, accepted the other reading, or a custom correction) were applied to the raw register. Rulings still pending stayed open.
4. Every change recorded in a corrections log with its basis. Doubts needing civil records went on a separate lookup list.
5. Image crops kept for every open reading.
6. Interpretation phase: surname, forename and townland interpreted using the evidence hierarchy, with basis and confidence.

## Surname decisions made during interpretation

The authoritative list is `data/reference/surname_variants.csv`. These were the notable decisions, recorded here as examples of the reasoning:

- Variants confirmed as belonging to one family: Carabine, Carrabin, Carbary, Corbin and Corbine as Carbin variants. Mulrine and Mulreany. Dunleavy and Dunlevy. Gilday as a variant of Gildea (canonical Gildea). Furey as the primary spelling with Fury a variant. Breslan, Breslin and Bresland as variants of Breslin.
- Names accepted as canonical locally: McMullin, Timoney, Gallinagh.
- Readings accepted on census evidence: Black at p34 record 87 (not Keach), Doogan at p18 record 229 (not Dougan or Brogan).
- Names not recognised locally (Layden, Haslett, McGahern) stay as proposed readings backed by register links only, which is the "do not smooth incomers" rule in practice.

## Known open items at the end of the transcription phase

Open readings were tracked per page and record, for example p34 rec 87 father, p34 rec 101 mother and sponsors, p35 rec 105 surnames, p36 rec 124 sponsors, and several marriage entries on pp 41 to 43 with lost or doubtful witnesses, groom names or dates. Known cross-links include marriage p42 records 87 and 88 matching baptisms U_01 and U_02 on p36, and marriage p38 record 20 tying to baptism p36 record 111. These are listed in the project handoff note, not here, because they change as rulings are applied.

## Lessons for the next register

- Fill in this profile first, before any transcription.
- Agree the ditto and numbering conventions on a sample of pages, because they shape the schema.
- Keep the as-written layer stable and never overwrite it. Interpretation lives in its own columns with a comment.
- Settle the variant decisions in the shared variant files as they are made, because the same families recur across registers.
- Send the updated file, corrections log and image crops after each batch of changes, and say plainly if a changed file has not been sent.
