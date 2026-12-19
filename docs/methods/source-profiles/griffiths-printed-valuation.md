# Source profile: Griffith's Valuation, printed pages

Repo location: `docs/methods/source-profiles/griffiths-printed-valuation.md`

Follows the template in `docs/methods/image-only-source-method.md`. Status: draft, tested on two pages.

| Question | Answer |
|---|---|
| Source name and holder | Primary Valuation of Ireland (Griffith's Valuation), printed Valuation of Tenements. Images at Libraries Ireland (formerly askaboutireland.ie) |
| Reference number and image address pattern | Libraries Ireland: `https://griffiths.librariesireland.ie/gv4/z/pix/066/066103.jpg` is printed page 93, parish of Donegal, and `066104.jpg` is page 94. Images are supplied by the user |
| Date range and pages supplied | Pages 93 and 94 (parish of Donegal). The publication year is not printed on the page and is not yet recorded |
| Pages missing or not supplied | Drumnagahan and Keadew Lower on page 93 are not transcribed. Birchhill may continue on page 95 |
| Unit of record | A printed valuation line: one occupier and one area or value line |
| Page layout and printed columns | Map reference (number and letter), townland and occupier, immediate lessor, description of tenement, area (A. R. P.), rateable value of land, of buildings, total. `Ord. S.` under a townland name is the Ordnance Survey sheet, not the page number |
| Hand and clerk conventions | Printed. `Same` repeats the lessor above. Braces join lines that share a name, an area or a total. A dash means nil |
| Date conventions | None on the page |
| What the source can prove, and what it cannot | It shows who was rated for a holding, the lessor, what was on it, its area and value. It does not show where the occupier lived (a `Land` line has no house), family relationships, or that the same name in two townlands is one person |
| Corroborating sources, in order of use | Libraries Ireland index (names per townland), Valuation revision books, Valuation maps, estate rentals, civil and parish records |
| Known risks (binding loss, faded ink, gaps, missing pages) | Broken type (9 and 0, 5 and 6, and faint braces are the usual traps) |
| Transcription protocol (see section 3A) | See below |
| Key format | File name (townland and printed page) and the `line` column |
| Schema differences from the register template | Valuation columns, and group columns for bracketed values. See the folder's `SCHEMA.md` |
| Position in the source hierarchy | Holding evidence for the 1850s |
| Repo location of raw and normalised files | `data/source/griffiths/printed/`. No normalised file yet |

## Transcription protocol

- **Image to read from:** the full-size page image. Not a screenshot of the viewer.
- **How the page is cut:** crop one townland block, then the name columns, the area column and the value columns separately, and enlarge 3 times.
- **Enhancement allowed:** greyscale and enlargement of a working copy only. No sharpening or thresholding.
- **Trouble spots:** broken digits and faint braces. Read the plot column against the braces before assigning a plot to a value line.
- **Doubt markers:** `reading` of `probable` or `possible`, with the reason in `notes`. A gap is left empty.
- **Reference check:** names may be compared with the Libraries Ireland index for the townland after reading. The index does not overwrite the page. A doubtful surname is checked against the census (`../cross-source-surname-evidence.md`).
- **Evidence kept:** the image address, size and SHA-256 in `SCHEMA.md`.
- **Companion reading:** only for a doubt the arithmetic does not settle.
- **Source-specific checks:** the lines must add to the printed townland totals for area (40 perches to a rood, 4 roods to an acre) and for each value column (12 pence to a shilling, 20 shillings to a pound). Land plus buildings must equal the total for each line or bracket.
- **Test result:** page 93, Mullanalamphry, 22 lines. All four printed totals and every line or bracket total agree. The 15 distinct occupier names match those in the Libraries Ireland index for the townland. Page 94 with the foot of page 93, Druminnin, 55 lines: all four totals agree after two broken acre digits were read as 13. The occupiers match the Libraries Ireland index.
