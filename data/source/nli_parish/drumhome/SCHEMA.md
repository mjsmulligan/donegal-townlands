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
