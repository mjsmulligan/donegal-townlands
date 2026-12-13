# Drumhome (Drumholm) parish register: data schema (DRAFT)

Source: NLI microfilm 04599/06 (baptisms, images `vtls000631918_NNN`) and 04599/07 (marriages, images `vtls000631919_NNN`). Profile: `docs/methods/source-profiles/drumhome-register.md`.

Location: `data/source/nli_parish/drumhome/raw/`. The stage 1 and stage 2 design, keys, status values, reference data and the rule that raw files change only by reviewed adjudication are the same as for Tawnawilly: see `data/source/nli_parish/tawnawilly/SCHEMA.md`. Only the differences are listed here.

## Differences from Tawnawilly

- Key prefix `DRH`, for example `DRH-B-p004-r1` and `DRH-M-p004-r1`. The page number is the NLI image number, not the clerk's leaf number. Prefix agreed 2026-12-06. The folder name follows Logainm (Drumhome, 785).
- Rows start as `single_reader` with the resolution columns empty. The user expects to resolve many readings himself. Second readings are companion readings, made only for the uncertainties put to a companion, and are recorded as set out in section 5A of the Tawnawilly schema: `reading_1` is the primary reading, `reading_2` the companion reading, the outcome opens `resolution_note`, and the question and the companion's reasons go in `comment` (`Q:` and `Companion:`). There is no blind second reading of whole pages, and a clear row may stay `single_reader`.
- More fields per entry, so the reading string is longer. Baptisms: `baptism date | forename surname | B: birth date | F: father | M: mother | residence | S: sponsors | baptiser`, with `Rem:` when the clerk wrote a remark. Marriages: `date | groom x bride | R: residences | Imp: impediment | W: witnesses | WR: witness residences | priest`, with `Rem:` for remarks. B:, R:, Imp:, WR: and Rem: are additions to the Tawnawilly markers, agreed 2026-12-06.
- The year is printed once in the page heading, so it is carried onto each row and said so in the comment. Latin months are written as English abbreviations.
- Marriage readings also carry the parents (`Par:`), their residences (`PR:`) and the Latin banns note (`Banns:`), in the order `date | groom x bride | R: | Par: | PR: | Imp: | W: | WR: | priest | Banns: | Rem:`. These three markers are proposed and await the user's confirmation.
- Extra markers: `[?]`, `[illegible]`, `[torn]`, `[struck: ...]`, `[blank]`, `[not read]`.
- Rows read from native-size crops say so in the comment. Baptism pages 4 and 5 are read that way. Marriage images 4 to 10 are read that way too.

## Normalised files (stage 2)

`normalised/build_normalised.py` builds `drumhome_baptisms_normalised.csv` and `drumhome_marriages_normalised.csv` from the raw files (DECISIONS.md, 2026-12-12). Run it from the repo root; `--check` fails if the committed outputs differ. Never edit them by hand.

- It reads each reading string into columns and puts every written place through the shared matcher (`tools/place_match.py`), with civil parish 785 settling shared names. A matched residence gets `logainm_id`, `townland` and `townland_status` (`exact` or `alias`); one the matcher does not know is kept as written with no ID and the status the matcher gave (`unmatched` or `ambiguous`). Nothing is blanked.
- No name is changed. Latin forenames and surnames stay as the clerk wrote them, because no given name variant or surname grouping has been agreed for this register.
- A mark of doubt (`[?]`) is taken out of the value and the field is named in `doubtful_fields`. An annotation inside a value, `[torn]`, `[illegible]`, `[blank]`, `[not read]` or `[struck: text]`, is taken out of every field (names, residences, sponsors, witnesses, priest, baptiser) and kept in `annotations` as `field:kind`, or `field:struck=text`, joined by `;`. Values in a `;` list are named by place (`sponsor2`, `groom_residence`). A whole value that is an annotation is empty. When one word is left in a name, it is the surname if the annotation came first (`[torn] Trower`) and the forename if it came after (`Brigida [struck: Torrens]`). Other bracketed notes (a blot, faint writing, a later note) stay as written in the free-text remark and impediment.
- A `resolved` row is read from `resolved_reading`; every other row from `reading_1`. `raw_status` carries the raw status through.
- Baptisms: `date_iso` is the baptism date, `birth_date_iso` the birth date, with child, father, mother, residence, up to four sponsors, the baptiser and any remark. Marriages: groom and bride, each residence, the impediment, up to three witnesses, the priest and any remark.
- Marriages also carry the groom's and bride's parents' residences (`PR:`), each placed through the same matcher as the couple's. Not read into columns: the parents' names (`Par:`), the witnesses' residences (`WR:`) and the banns note (`Banns:`). `Par:` and `Banns:` await the user's confirmation. The raw file keeps them all.
- The stories read these files (`tools/events.py`, `REGISTERS`). A `single_reader` row is published, and a field the reader marked doubtful is named in the caption (the user, 2026-12-12). A baptism is attached to a townland by its residence and a marriage by the couple's or their parents' residence, never a witness's, and only where the matcher found the townland (`exact` or `alias`). A baptism must be 100 years old and a marriage 75 (`docs/TOWNLAND_STORY_SPEC.md`).

