# Clogher status (Clogher DED, Donegal)

Page: `docs/story.html?t=clogher`, the shared Story player. Story data: `records/story.json`; published data: `docs/data/clogher.js`. Both are written by `python tools/build_story.py clogher`. Authored study material is in `townland.json` and `content.json`.

## Sources in
- Griffith's Valuation (mid 1850s), Parish of Donegal, page 96, transcribed from an image into `content.json` (`griffiths.rows`). Areas (with the water entry) and total valuations add exactly to the printed totals.
- Census 1901, 1911, 1926 (`data/source/census/`, extracted to `records/census.json`). Clogher townland rows only: 125, 112 and 89 people in 27, 23 and 20 households.
- townlands.ie for area, Irish name and neighbours.
- Tawnawilly registers: only a page index exists (held by the user outside the repository), no names, so no Clogher baptisms or marriages yet.

## Baptisms and photograph (first recorded 2026-11-18)
- 7 register baptisms whose place is written Clogher (1873-75). TAW-B-p015-r180 was resolved by the user on 2026-11-18 (26 Jan 1875, father Patrick Bresland, a rarer variant of Breslin) and is now included. "Cloghan" (TAW-B-p013-r164) is a different place name on the page and is not included.
- `docs/media/townlands/clogher/clogher-landscape.jpg` (the user's personal photo, 2026-11-18) is the header photograph, shown on the story's title moment.

## Missing
- Tithe Applotment, valuation revision books, civil BMD from 1864, parish register entries.
- Land and buildings split of each Griffith's valuation (the transcription holds totals only). Those two columns are blank.
- Links to the original records: census page URLs and the Griffith's page. Research principles ask for these.

## Open
- Griffith's lots 3 and 20 areas are the least certain readings. Publication year and union still to confirm.
- 1926: four ages missing, three Hone women with no age, "English Only" for everyone, Kone, two Flanagan women both named Unity (82 and 62).
- 1911: house numbers 12 and 15 have no Clogher rows.
- Further open items are kept in `questions` in content.json. The story does not show them.

## Notes
- Built from the earlier Clogher Claude Doc study (27 Oct 2026). Its Griffith's map plan, "Who held land beside whom" section and "On the map" paragraphs are left out, because the map is not part of the standard process.
- The family counts in `content.json` count everyone in a household headed by that surname. The study counted everyone carrying the surname, so people totals differ (for example Flanagan 1926: 1 here, 4 in the study). Household counts agree in every case.
- Two infants recorded as age 0 in 1926 (James Hone, form 2, and John Lynch, form 11) were born 1925 or 1926 and only just meet the 100 year rule this year.

## Handover (historical: the first Clogher page, built for the former walk)
- Outcome: Clogher page built on the per-townland engine, with the Griffith's transcription, 11 family plates and a smaller-families plate.
- Validation: `python tools/validate.py` ok; page renders with 20 plates and no script errors.
- Review: no independent review yet.
- Next step (research part still outstanding): add the Griffith's land and buildings split and the original-record links.
