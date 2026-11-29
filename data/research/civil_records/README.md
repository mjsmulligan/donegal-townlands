# Civil records research files

`mccadden_gedcom_corrections.csv` is a list of proposed changes and additions for the user's own GEDCOM, found by comparing the McCadden study's civil rows (`data/source/civil_records/`) with the people in `townlands/*/records/people.json`. The repo never reads or edits the GEDCOM.

Columns: `item`, `gedcom_person` and `gedcom_ptr` (the person as the tree files hold them, blank for a person not in them), `fact`, `gedcom_has` (the tree's value, as written), `civil_says` (the civil rows, as written, each with its row ID), `civil_rows`, `kind`, `basis` (why the civil row is thought to be the same person or event), `suggested_action`, `status` (always `proposed`) and `note`.

`kind` is one of:

- `source_to_add`: the civil row agrees with the tree; cite it.
- `date_more_exact`: the civil row gives an exact date where the tree has an estimate or only a month.
- `date_differs`: the civil row and the tree give different dates for what looks like the same fact. Not resolved here.
- `fills_gap`: the civil row supplies something the tree lacks, such as a spouse's surname.
- `possible_addition`: a person or event the tree files do not hold, for the user to check against the GEDCOM.
- `check`: a difference or a gap held open.
- `differs_hold_open`: a difference that follows from the source hierarchy and is left open.

A match here is a proposal by name, place, parents and informant. It is not a link between records. Absence of a person from a study table is not evidence. Place spellings and the McCadden surname row were verified by the user on 2026-11-29, so a place written Stranass is matched to Straness and McAdden and McAdam are grouped with McCadden.
