# Townland story

The only public townland presentation: a generated, playable account of one townland. Code and tests are authoritative for schema and layout detail; this file holds the rules.

## Files

| File | Role |
|---|---|
| `tools/build_story.py <name>` or `--all` | Writes `townlands/<name>/records/story.json` and `docs/data/<name>.js`. Media is not copied: pages read it from `docs/media/` |
| `engine/story.html` | The one player, copied to `docs/story.html?t=<name>` |
| `tools/build.py` | Writes the map index `docs/index.html` from `engine/index.html` |

Change templates and inputs, never built output. `--all` writes only cases that have a story. Inputs are read only: the place record, the event feed (`tools/events.py`), `records/census.json`, `content.json`, media and the surname dictionary.

## Story shape

A beat is one moment with a caption, a time, a place, evidence and a certainty (`stated` or `possible`). Beats are generated from records; none is written by hand except the authored captions below.

1. The townland: title, then the estate, valuation, parish register and census milestones that have evidence, and dated photographs.
2. Closing card, where the exploration hub opens.
3. Family threads: one per surname (verified variants only), from census households, register entries and civil events. Where the user has accepted authored family beats, those families keep their own captions, and every other surname the records hold is still told by the records alone (the user, 2026-12-18), so a townland story surfaces all its data. A blank surname and the placeholder "unresolved" are not families. The title counts the families told.

- A case with fewer than two events gets a title card and a note, nothing to play. Exception (the user, 2026-12-12): a case with at least one parish register event (baptism or marriage) has a story, however short. The same holds for a case with at least one civil record (the user, 2026-12-22).
- A register entry read by a single reader is published like any other, for every register. What the reader marked doubtful is named in the caption ("The page is unclear on the date."), and a doubtful place is told with "possibly".
- A case without coordinates gets data but no page. Report doubtful coordinates; do not correct them silently.
- A build failure on one case is reported and does not stop the run. Rebuilding unchanged inputs gives identical files.
- There are no beats comparing returns. Marriage-register beats depend on the register: the Tawnawilly marriages name no townland, so they have beats only where a record linked in `data/source/nli_parish/tawnawilly/normalised/links.csv` places the couple (decided by the user on 2026-12-28). From a child's baptism or birth, the card says when that child was baptised or born. From the civil entry of the same marriage, the parish and civil entries share one card, which leaves out witnesses. The Drumhome marriages record the residence of each party and of their parents, so, as decided by the user on 2026-12-12, a Drumhome marriage gets a townland beat and enters the surname's family thread where a residence in the entry reads exactly the townland (the couple's residences or their parents'; not witnesses'). A residence that is not an exact or user verified match to a townland attaches nothing. Civil marriages are told where a party's residence is the townland.
- The parish register milestone lists every baptism and marriage it counts, in the same way as the civil overview; tapping a name shows the entry, with its register page where held (the user, 2027-01-02). The list replaces the cover image.
- The civil records overview lists every record it counts, grouped into births, marriages and deaths in time order. Tapping one shows what its source row holds, with a way back to the list (the user, 2026-12-22).
- Where the register page of a civil record is in the media library, its panel has a second tab showing the page, with the General Register Office credit, so the transcription can be checked against it. This holds in the overview and in the family's own beat (the user, 2026-12-22).
- A civil marriage is worded the same way in both families' stories: the groom first, then the bride.

- The townland title card and each family header slide end with "Also found in records under ..." when there are other spellings (the user, 2027-01-02). For a townland these are its agreed aliases and accepted census spellings; for a family, the spellings its dictionary row groups that this townland's own records use.

## Exploration hub

Destinations (family threads, record sources, the 1825 map, photographs) are derived from the published beats by `tools/story_destinations.py`. Nothing is listed by hand and empty groups are not drawn. Household by household exploration covers 1901, 1911 and 1926, for each year whose held return is complete.

## Captions

The teller is a local seanchaí: unhurried, warm, speaking to people who know nothing about records.

- Third person, past tense, plain words. No "I" or "we".
- People are the subject. Short sentences, one thing at a time.
- Evidence only. Where it is silent, say nothing: no speculation, leads or open questions.
- Warmth comes from facts, not adjectives, feeling words, rhetorical questions or morals.
- No source talk ("the records show", "is recorded as"), IDs or dashes.
- Full name at first mention, then first names. Full dates for weddings, deaths and registrations, otherwise years.
- Spellings as recorded. Numbers up to twenty in words, dates in figures. "About" for estimated ages and years.
- Absence from a return is not departure. Tell a departure, emigration or death only when a source states it.
- A photograph caption says who is named, never who is where, and adds no date or age.
- Cause of death only when plainly recorded and over 50 years old.
- Record a conflict in the townland `STATUS.md`; never resolve it silently.
- One to three sentences, 15 to 35 words preferred.

Certainty depends on the research question, not the provenance:

- `stated`: tell it plainly.
- `possible`: say "possibly" exactly once, at the point of the link. No other hedge is allowed.
- Where two readings or households fit equally, build no link. A disputed register reading is told with the uncertain detail named in plain words.

### Authored family captions

`data/research/associations/<slug>_family_beats.csv` (`families`, `sort`, `caption`, `covers_census_years`) holds the authored family captions. Every row is published; there is no approval step. A caption replaces a generated census beat only for years listed in `covers_census_years`, added after the user has compared the two. Mentioning a year in the text replaces nothing.

## Checks

The build stops on a beat with a missing field, duplicate id, unknown evidence, a number not in the evidence, a wrong count (`tools/story_claims.py`), source talk, a dash or a misused hedge. `tools/validate.py` rechecks every committed story. Caption length warnings and `for review` lines do not fail.

Family census captions count households, not head rows. Where a house number holds more than one form with a head, each is a household; where a household returns several heads, name none.

Privacy: baptisms must be 100 or more years old; census returns to 1926 are published records. A refused beat is listed in the build output. The user checks photographs.

## Player

- The reader moves the story: nothing advances by itself. Playback may be revisited later (17 December 2026). Explore opens the hub from the opening view, and "Explore more" from the last card of a family or record arc. The townland story has no closing card: stepping past its last moment, or following an old link to the closing card, opens the hub over that last moment.
- The opening shows the townland with no caption, with "Map", "Explore" and "Start".
- The back and forward arrows sit at the two ends of the timeline.
- There is no header. "Map", the townland name and "Credits" sit at the bottom. "Credits" and the short credit under an image open the Credits page (docs/credits.html).
- A caption card has no year title. A family's name and the townland's name remain.
- A head of household, or a group of census dots, opens that household: relation to head, name and age.
- `#beat=<id>` opens that moment. Arrows, swipe and Escape work.
- A family listed in a townland's transcribed Griffith's has a card for it in its own thread: who is listed, the lot and valuation lines, and the printed page.
- Reduced motion removes the zoom. Without the map library the story still works.
- Phones first: usable at 360 px with no horizontal scroll and 48 px controls; map beside cards on desktop.
- Photographs are shown whole, never cropped, and images have alt text.
- Every image in the story is enlarged the same way: a line says "Tap the image to enlarge it", and a tap opens it to pan by hand. There is no zoom button.
- A photograph with no event is placed only if its date is a four figure year.
- Caption duration is derived from word count, never set by hand.

## Map index

Satellite map with a light palette, no brown, and imagery credited. Every case with a point or outline appears. A card links to a story only where one exists.

## Open items

- Narration and music are not built. Sound must be off by default and never the only carrier of a fact.
- Check the Esri imagery terms (kept for now).
- Household exploration for 1911 and 1926.
- Which rule ranks the leading families (currently longest presence).
