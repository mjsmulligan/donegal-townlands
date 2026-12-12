Data Architecture

1. Purpose

Donegal Townlands uses a townland-centred research architecture to support the goals set out in "Research Goals" (RESEARCH_GOALS.md).

Historical sources are acquired and processed through source-specific pipelines. Shared reference data supports consistent interpretation and organisation across those sources. The resulting research is brought together for townland-centred publication.

The architecture should support the acquisition, understanding and presentation of historical evidence without imposing unnecessary common models or workflows.

2. Architectural structure

The architecture has four practical parts:

Part| Responsibility
Source material| Preserve original records, datasets, documents and images.
Source processing| Extract, transcribe, normalise and organise material using source-appropriate methods.
Shared research references| Provide common place and name knowledge used across relevant sources.
Townland research and publishing| Bring available material together into accessible townland histories.

These parts describe responsibilities rather than mandatory technical layers or a universal data schema.

3. Source material and processing

Original source material is preserved separately from derived research data. Where possible, the original format and source information are retained, including provenance and links to the custodian or original record.

Each source has its own acquisition and processing requirements. Census returns, parish registers, civil records, Griffith's Valuation and other historical material differ in format, coverage and the work needed to interpret them.

Processing may include extraction, transcription, correction, normalisation and association with places. These operations should retain the relationship to the original evidence and preserve source-specific information.

There is no requirement for every source to follow the same workflow or produce an identical record structure.

Unresolved readings, unmatched records and incomplete research remain available as research material. Processing should not silently discard information simply because it cannot yet be resolved.

4. Shared reference knowledge

The project maintains shared reference data where knowledge is useful across multiple sources.

The principal examples are:

- Places: Logainm provides the authoritative place identities and identifiers. The project maintains additional name aliases and corrections where required. "tools/place_match.py" provides shared place matching for relevant source pipelines.
- Names: Surname and given-name references record established spelling equivalences and support consistent grouping and comparison.

Reference knowledge is used where relevant during source acquisition, transcription, processing and normalisation. Its scope depends on what the information represents. A surname equivalence may apply generally, while a place alias or recording convention may be specific to a locality or source.

Surname groupings provide a practical way to organise research within townlands. They do not establish that everyone sharing a surname is related.

Reference data should evolve through research discoveries. It should not become a separate administrative framework or a requirement that every source must use every reference.

5. Townland research

The townland is the principal unit for organising and presenting research.

Townland cases bring together the material relevant to an identified place. They may contain different combinations of source data, derived records, research notes, maps, media and authored content.

The structure and depth of research will vary between townlands. A case does not require comprehensive source coverage, resolved identities or a complete family history.

Different sources may contribute different kinds of evidence. Their data structures should remain appropriate to those sources, while providing the information needed for townland research and publication.

6. People, families and other relationships

People and families are important subjects within townland research, but the architecture does not require a comprehensive person or family model.

Surname-based groupings provide a practical way to organise family-related material. More detailed genealogical research and links between individuals can be undertaken where useful, but are optional enrichment rather than prerequisites for townland research or publication.

Person-level identity modelling and broader social relationship modelling remain possible future developments. They are not part of the current foundational architecture.

Other historical subjects, including landholding, properties, institutions and local traditions, should be represented according to the sources and research questions involved. They do not need to be forced into a genealogical model.

7. Publishing

The publishing process brings relevant townland research together into a consistent reader experience.

The Story pipeline provides a common publishing interface. Source-specific data and authored research are converted into presentation data that the shared website can display.

The publishing process should accommodate differences in the material available for each townland. It should make the best available research accessible without requiring uniform source coverage or comprehensive identity resolution.

The presentation data is a derived output, not the underlying research model. It can be regenerated from its inputs without replacing or overwriting source material and researcher-authored content.

8. Evidence and interpretation

The architecture must preserve the distinction between:

- Original source material.
- Transcription or extraction.
- Normalised or corrected values.
- Research interpretation.
- Historical conclusions and published narrative.

Technical validation checks that data is structurally usable and that processing has not introduced errors or lost information. It does not certify historical accuracy.

Publication should represent the best current understanding supported by the evidence. Uncertainty should be communicated where it matters, but administrative statuses or incomplete processing should not create artificial doubt or prevent useful research from being presented.

9. Architectural boundaries

The current architecture does not require:

- A universal observation or assertion schema.
- A comprehensive person or social relationship graph.
- A mandatory master GEDCOM or person-resolution process.
- A universal source acquisition or processing framework.
- A separate reference-data management system.
- Proposed, verified or approved gates for all research material.
- Identical research coverage or structures across townlands.

New shared structures should be introduced only where actual research and implementation demonstrate a need. Source-specific solutions remain preferable where they are simpler and preserve the character of the evidence.

10. Evolution

The architecture is intended to evolve with the research.

New sources and research requirements may justify changes to existing structures or the introduction of additional capabilities. Such changes should build on the working system rather than create parallel models.

The guiding test is:

«Does this protect the integrity of the research, or does it prevent us from seeing research that already exists?»
