Project Decisions

This document records decisions that continue to guide work across Donegal Townlands. It is not a development log or a substitute for the research goals, data architecture, source methods or specialist specifications.

1. Townland-centred research

- The townland is the principal unit for organising and presenting research.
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
- Qualifiers such as Upper, Lower and Middle identify distinct places. They must not be dropped or treated as interchangeable.
- Surname and given-name equivalences are maintained in shared reference data. New equivalences are agreed with the user before being added.

See "docs/GAZETTEER_SPEC.md", "data/reference/" and the relevant source methods.

4. Families and identity

- Surname is the practical grouping used for family threads in townland stories.
- Grouping people under a surname does not establish that they are related, or that records refer to the same individual.
- The project does not depend on a GEDCOM or a comprehensive family tree. A GEDCOM acquisition method may be developed separately if useful.

See "docs/DATA_ARCHITECTURE.md" and "docs/TOWNLAND_STORY_SPEC.md".

5. Publication and interpretation

- Publish the best-supported understanding while retaining material uncertainty and conflicting evidence.
- Do not silently resolve disputed evidence or turn a plausible association into an established identity.
- Presentation should make the history accessible while keeping the underlying evidence available for readers who want to examine it.

See "docs/TOWNLAND_STORY_SPEC.md" and the relevant source specifications.

6. Parish registers in townland stories

- A parish register event is attached to a townland only where its own residence reads exactly that townland or a spelling the user has verified. Anything else is kept as recorded and attaches nothing.
- A townland with at least one parish register event has a story, however short.
- The Drumhome marriage register records the residence of each party and of their parents. A Drumhome marriage gets a townland beat, and joins the surname's family thread, where the couple's or their parents' residence reads the townland. Witnesses' residences do not attach it. The Tawnawilly marriages name no townland and have no beats.

See "docs/TOWNLAND_STORY_SPEC.md" and "docs/methods/source-profiles/drumhome-register.md". Decided by the user, 2026-12-12.
