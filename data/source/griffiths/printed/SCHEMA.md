# Griffith's Valuation printed pages: our transcriptions

One CSV per townland and printed page, read from an image of the page under `docs/methods/source-profiles/griffiths-printed-valuation.md`. The Libraries Ireland index files in the folder above are custodian data and are not changed by anything here.

File name: `<townland>_valuation_page<printed page, 3 digits>.csv`. The images are not held in the repository.

| Column | Meaning |
|---|---|
| line | Order on the page within the townland |
| plot_as_printed, letter_as_printed | Map reference. A printed dash is `-` |
| occupier_as_printed, lessor_as_printed, description_as_printed | As printed. `Same` is kept and not expanded |
| area_a, area_r, area_p | Acres, roods, perches |
| land_*, buildings_* | Rateable annual valuation in pounds, shillings, pence |
| total_* | Total annual valuation |
| area_group | Lines that share one printed area. The area is on the first line of the group |
| total_group | Lines that share one printed total. The total is on the first line of the group |
| reading | `certain`, `probable` or `possible` |
| notes | Basis for doubt, or what the print does |

In a number column `nil` means the page prints a dash. An empty cell means nothing is printed on that line, usually because the value is bracketed with another line. A changed reading is recorded in `notes` with the old value.

## Pages held

| File | Image read | Printed totals |
|---|---|---|
| `mullanalamphry_valuation_page093.csv` | https://griffiths.librariesireland.ie/gv4/z/pix/066/066103.jpg (supplied by the user, 1802 by 2537 pixels, SHA-256 ee9f49fd3721b9c1a4080635b4fa87c61d9cfed1aad55fa4c936288d4313f7e1) | Area 179a 0r 15p, land £53 4s 0d, buildings £6 13s 0d, total £59 17s 0d. The lines add to all four |
| `druminnin_valuation_page093.csv`, `druminnin_valuation_page094.csv` | Page 93 as above (plots 1 to 3a). Page 94: https://griffiths.librariesireland.ie/gv4/z/pix/066/066104.jpg (supplied by the user, 1803 by 2536 pixels, SHA-256 67b30b504b51b38a738c07e5af02f36441e877ef5691a218e4907e4471e2527e) | Area 313a 0r 1p, land £82 12s 0d, buildings £13 18s 0d, total £96 10s 0d. The lines of both files together add to all four |
| `birchhill_valuation_page094.csv` | Page 94 as above | No total on the page: the townland may continue on page 95. Each line or bracket adds |
