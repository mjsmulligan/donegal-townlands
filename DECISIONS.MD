Project Decisions

This document records decisions that continue to guide work across Donegal Townlands. It is not a development log or a substitute for the research goals, data architecture, source methods or specialist specifications.

1. Townland-centred research

- The townland is the principal unit for organising and presenting research. Where a source is organised by street rather than by townland, such as a town's census returns, its records attach to a settlement record identified by the Logainm town ID (16 December 2026).
- Research follows the surviving sources and develops incrementally. A townland does not need comprehensive records or a complete family history to be worthwhile.
- People and families are important to the history of a place, but the project is not organised as a comprehensive genealogy or person-linking exercise.

See "docs/RESEARCH_GOALS.md" and "docs/DATA_ARCHITECTURE.md".

2. Source evidence and preservation

- Preserve original source material and its provenance. Do not silently alter source data.
- Acquisition and processing remain appropriate to each source. There is no requirement for a universal source schema or workflow.
- Transcription, normalisation, correction and interpretation must remain distinguishable from the original evidence.
- Unresolved readings, unmatched records and incomplete research must remain visible rather than being silently discarded.
- Local knowledge can inform interpretation and resolve ambiguity, but must not override documentary evidence without an identifiable basis.
- Where possible, published evidence should link readers to the original record or source, not only to a transcription or derived dataset.

See "docs/DATA_ARCHITECTURE.md" and the relevant source profiles and methods.

3. Places and names

- Logainm provides the authoritative identities and identifiers for recognised places.
- Place matching uses the shared place-matching process and agreed aliases. Source spellings remain available as recorded.
- A town is a Logainm place in its own right, separate from the townland and the electoral division of the same name, and its streets are Logainm places within it. A street label in a source stays as written. Its link to a Logainm street rests on an exact name or on a reading agreed with the user, and a name that is both a street and a townland is not matched automatically (16 December 2026).
- Qualifiers such as Upper, Lower and Middle identify distinct places. They must not be dropped or treated as interchangeable.
- Surname and given-name equivalences are maintained in shared reference data. New equivalences are agreed with the user before being added.
- Local surname evidence, from a shared source-agnostic mechanism, may help resolve an ambiguous record from any source, from the start of transcription. It never overrides a clear image reading, and a context-assisted reading is not counted as fresh evidence (14 December 2026).

See "docs/GAZETTEER_SPEC.md", "docs/methods/cross-source-surname-evidence.md", "data/reference/" and the relevant source methods.

4. Families and identity

- Surname is the practical grouping used for family threads in townland stories.
- Grouping people under a surname does not establish that they are related, or that records refer to the same individual.
- Authored family captions (a family beats file) are published as written. There is no proposed or accepted step: uncertainty belongs in the caption, and a surname with no authored caption is still told by the records alone (19 December 2026). A beat's certainty is now only `stated` or `possible`; the third level `accepted` was removed (20 December 2026).
- The project does not depend on a GEDCOM or a comprehensive family tree. A GEDCOM acquisition method may be developed separately if useful.

See "docs/DATA_ARCHITECTURE.md" and "docs/TOWNLAND_STORY_SPEC.md".

5. Publication and interpretation

- Publish the best-supported understanding while retaining material uncertainty and conflicting evidence.
- Do not silently resolve disputed evidence or turn a plausible association into an established identity.
- Presentation should make the history accessible while keeping the underlying evidence available for readers who want to examine it.

- A register marriage that records no townland may be placed from another record of the same couple. The card says what the townland rests on. Where the civil and parish registers hold the same marriage, they share one card, which leaves out witnesses (28 December 2026). Records are joined as pairs, anchored on the parish marriage, without person records or automatic chains.

See "docs/TOWNLAND_STORY_SPEC.md" and the relevant source specifications.

6. Media

- Published media has one canonical place, the library "docs/media/", filed by subject or provenance. Stories reference it by path and never copy it. The build must not create, replace or delete media. Generated images, such as the census form pages, are made once by their own tool, reviewed and committed (18 December 2026).
- A source image is described by its collection folder, docs/media/sources/<collection>/ (source.json and media.csv), not by a townland's sheet. Townlands name the images they show, and a scan command, tools/media_scan.py, adds rows for new images from their file names (18 December 2026).

See "docs/MEDIA_SPEC.md".
