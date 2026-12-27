# Griffith's Valuation printed pages: our transcriptions

One CSV per townland and printed page, read from an image of the page under `docs/methods/source-profiles/griffiths-printed-valuation.md`. The Libraries Ireland index files in the folder above are custodian data and are not changed by anything here.

File name: `<townland>_valuation_page<printed page, 3 digits>.csv`. The page images are held in `docs/media/sources/griffiths/`.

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

In a number column `nil` means the page prints a dash. An empty cell means nothing is printed on that line, usually because the value is bracketed with another line. A line with no name that shares an `area_group` with named lines is land those people hold together; its plot is listed with each of them. Exempt property is not given its own row: it is described in `notes` on the line that says `(See Exemptions)`, so the rows add to the rateable totals. A changed reading is recorded in `notes` with the old value.

`coverage.csv` is a running record of transcription work completed, not a complete audit of the townlands in a parish or of what Griffith lists there. It has one row per townland transcribed: `townland` (folder name), `parish`, `pages`, `complete` (`yes` or `no`) and `notes`. A townland added here needs its row there.

The build takes transcribed values from these files only (`tools/griffiths.py`). It uses a townland only when its row says `complete=yes`, and joins all its page files.

The pages are read from the printed page image, one row per printed line, with `Mc` for the printed turned comma. `cullionboy` page 095 was first taken from screen grabs and has since been redone from the printed page image; most of its rows are still marked `probable`.

## Pages held

| File | Image read | Printed totals |
|---|---|---|
| `tinnycahil_valuation_page089.csv`, `finnabanes_valuation_page089.csv` | https://griffiths.librariesireland.ie/gv4/z/pix/066/066099.jpg (supplied by the user, SHA-256 fc8b6103d50a53876e7ceb653d3ed46d0f70c6bc27f3f92ca27a5092274c0582) | Tinnycahil 113a 0r 35p, land £52 15s, buildings £5 10s, total £58 5s. Finnabanes 188a 1r 29p, land £61 12s, buildings £8 10s, total £70 2s. The lines add to all |
| `carnbeagh-north_valuation_page090.csv`, `carnbeagh-south_valuation_page090.csv`, `clarcam_valuation_page090.csv` | https://griffiths.librariesireland.ie/gv4/z/pix/066/066100.jpg (supplied by the user, SHA-256 c08e542bf2c03f833ba3f27d1399f9986900cdbab601514c39970d66cc9d92d6) | Carnbeagh North 89a 2r 24p, land £33 15s, buildings £4, total £37 15s. Carnbeagh South 60a 2r 11p, land £25 15s, buildings £2 15s, total £28 10s. The lines add to all |
| `clarcam_valuation_page091.csv`, `craigroe_valuation_page091.csv`, `keeldrum_valuation_page091.csv`, `spierstown_valuation_page091.csv` | https://griffiths.librariesireland.ie/gv4/z/pix/066/066101.jpg (supplied by the user, SHA-256 2b31be968e19b8eb571a7ac52f2b2d9b900ddfbd9b400e3a7e479afa586dc6d6) | Clarcam (pages 90 and 91) 245a 2r 9p as printed against 245a 2r 6p from the lines, land £110 3s, buildings £25 2s, total £135 5s. Craigroe, Keeldrum and Spierstown lines add to their printed totals |
| `drumbarren_valuation_page092.csv`, `clardrumbarren_valuation_page092.csv`, `clardrumnagahan_valuation_page092.csv`, `clarlougheask_valuation_page092.csv`, `drumnagahan_valuation_page092.csv`, `drumnagahan_valuation_page093.csv`, `keadew-lower_valuation_page093.csv` | https://griffiths.librariesireland.ie/gv4/z/pix/066/066102.jpg (supplied by the user, SHA-256 ecf37034c274fa04782e97ad41b214293a72dbc0e098331a1c209c38b9b48b43) and page 93 as for Mullanalamphry (next row) | The lines add to every printed total |
| `mullanalamphry_valuation_page093.csv` | https://griffiths.librariesireland.ie/gv4/z/pix/066/066103.jpg (supplied by the user, 1802 by 2537 pixels, SHA-256 ee9f49fd3721b9c1a4080635b4fa87c61d9cfed1aad55fa4c936288d4313f7e1) | Area 179a 0r 15p, land £53 4s 0d, buildings £6 13s 0d, total £59 17s 0d. The lines add to all four |
| `druminnin_valuation_page093.csv`, `druminnin_valuation_page094.csv` | Page 93 as above (plots 1 to 3a). Page 94: https://griffiths.librariesireland.ie/gv4/z/pix/066/066104.jpg (supplied by the user, 1803 by 2536 pixels, SHA-256 67b30b504b51b38a738c07e5af02f36441e877ef5691a218e4907e4471e2527e) | Area 313a 0r 1p, land £82 12s 0d, buildings £13 18s 0d, total £96 10s 0d. The lines of both files together add to all four |
| `birchhill_valuation_page094.csv`, `birchhill_valuation_page095.csv` | Page 94 as above; page 95 as for Cullionboy | Area 208a 0r 38p, land £77 14s 0d, buildings £11 11s 0d, total £89 5s 0d. The lines of both files add to all four |
| `cullionboy_valuation_page095.csv` | `griffiths-donegal-p095-cullionboy.jpg` (supplied by the user, SHA-256 d005c096f0fed5b0766ef8d941c5f5c07d5bd2db20d9f7b5bb420fd6abaf0fa9) | Area 1653a 3r 0p, land £82 18s 0d, buildings £10 9s 0d, total £93 7s 0d. The lines add to all four |
| `corveen_valuation_page095.csv` | Page 95 as for Cullionboy | Area 232a 0r 31p, land £82 3s 0d, buildings £7 17s 0d, total £90 0s 0d |
| `clogher_valuation_page096.csv` | https://griffiths.librariesireland.ie/gv4/z/pix/066/066106.jpg (supplied by the user, SHA-256 93422046a9463ea1dae81fbb2326a3386504a33f5a2cdb55b81a505b4a49699e) | Area 1281a 2r 35p, land £98 18s 0d, buildings £13 16s 0d, total £112 14s 0d. The lines add to all four |
| `meenabrock_valuation_page097.csv`, `keadew-upper_valuation_page097.csv`, `islands-in-lough-eask_valuation_page097.csv`, `clarcarricknagun_valuation_page097.csv`, `drumrat_valuation_page097.csv` | https://griffiths.librariesireland.ie/gv4/z/pix/066/066107.jpg (supplied by the user, SHA-256 bb012b33829bef3421fa11c1e446036e35855adf6d61ef28e2743b92d92614a7) | The lines add to every printed total. The islands in Lough Eask are not a townland and have no coverage row |
| `drumrat_valuation_page098.csv`, `drumlonagher_valuation_page098.csv`, `drumlaght_valuation_page098.csv`, `donegal_valuation_page098.csv` | https://griffiths.librariesireland.ie/gv4/z/pix/066/066108.jpg (supplied by the user, SHA-256 254fabd54ec0368a6cb99e28158afe1797bd53193794b3c8ca3b282387ea967d) | Drumrat (pages 97 and 98), Drumlonagher and Drumlaght lines add to their printed totals. Donegal has none on this page |
| `donegal_valuation_page099.csv` | https://griffiths.librariesireland.ie/gv4/z/pix/066/066109.jpg (supplied by the user, SHA-256 d7c20d35a62082d39ca6e03d60f5bedf7d671ed7e053b63ca5ff3f7370f3fd84) | None printed. Each line is checked for land plus buildings against total |
| `donegal_valuation_page100.csv` | https://griffiths.librariesireland.ie/gv4/z/pix/066/066110.jpg (supplied by the user, SHA-256 6204286c9426757968e81355af095e9366dd00d58d39f39f7f24144c215bb691) | No printed totals on this page |
| `donegal_valuation_page101.csv` | https://griffiths.librariesireland.ie/gv4/z/pix/066/066111.jpg (supplied by the user, SHA-256 7533b20eeb7c6f574b77a7eab6bff28b1be4a3beba69c93c5bef836706f666ae) | No printed totals on this page |
| `donegal_valuation_page102.csv` | https://griffiths.librariesireland.ie/gv4/z/pix/066/066112.jpg (supplied by the user, SHA-256 76b18d606183540ac59aa5b2d4aaf6d5837e94c5397e94bd7bc7f9f26c9b4b8d) | Donegal townland and town, pages 98 to 102: area 119a 0r 28p, land £116, buildings £1210, total £1382 5s. The lines add to all four |
| `tullaghcullion_valuation_page103.csv`, `glebe_valuation_page103.csv`, `tully_valuation_page103.csv` | https://griffiths.librariesireland.ie/gv4/z/pix/066/066113.jpg (supplied by the user, SHA-256 3b8eda8023f4c1e3da2695468520995bc0fdfcf1bea8d9dcac9ac2b6e7520b61) | Donegal exemptions total 14a 1r 5p, £261, and £1643 5s including exemptions. Tullaghcullion 66a 0r 25p, land £66 5s, buildings £11 10s, total £77 15s. Glebe rateable 74a 1r 14p, land £69 5s, buildings £24 5s, total £93 10s. The lines add to these. Tully is a part townland |

Town of Donegal, pages 99 to 102: the donegal files have one more column, `street_as_printed`, holding the printed street heading. The number on the street is in `letter_as_printed`. On Main-street all numbers fall under map plot 21; the pages for the other streets print only a dash in the plot column. Rows with only a total (half annual rents, tolls, yards) have a note saying so.
