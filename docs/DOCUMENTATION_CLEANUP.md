Documentation Cleanup

Project: Donegal Townlands
Branch: "doc_cleanup"
Purpose: Make project documentation accurate, concise and useful, without changing research data, application code or project architecture.

1. Objectives and working rules

- Give each instruction one authoritative home. Link rather than repeat.
- Keep general principles separate from specialist procedures and implementation detail.
- Remove obsolete or contradictory active guidance while preserving useful decision history.
- Avoid unnecessary process, status machinery and review gates.
- Preserve the user's authority over material research, editorial and architectural decisions.
- Optimise agent-facing documentation for clarity and token efficiency. Minimise duplicated context and load specialist detail only when relevant.
- Work incrementally. Discuss material changes before replacing documents.

Test for each passage: Does an assistant need this instruction here, or is it duplicated, historical, or better placed elsewhere?

2. Scope

Included:

- Assistant guidance and collaboration.
- Research and editorial principles.
- Decisions and project history.
- Architecture and specialist documentation.

Excluded:

- Research data, source records, new research or transcription.
- Publishing engine, application code and architecture implementation.
- Deleting useful history merely to shorten documents.
- GitHub Issues, recurring reviews or other project-management machinery.

Record genuine implementation problems separately.

3. Document hierarchy

Subject| Authoritative document
Project purpose and scope| "docs/RESEARCH_GOALS.md"
Data and publishing architecture| "docs/DATA_ARCHITECTURE.md"
Assistant entry point| "docs/ASSISTANT_GUIDE.md"
Research and evidence principles| "docs/RESEARCH_PRINCIPLES.md"
Decisions and history| "DECISIONS.md"
Places and place matching| Relevant place and gazetteer documentation
Source procedures and transcription| Relevant source methods and specifications
Story and editorial presentation| Relevant story specifications
Cleanup continuity| This document

The assistant guide is a routing page, not a second manual. Specialist documents should refer to authoritative guidance rather than reproduce it.

"RESEARCH_GOALS.md" describes what the project is trying to achieve. "DATA_ARCHITECTURE.md" describes how the research and publishing system supports those goals. Specialist specifications sit beneath these two documents.

4. Work packages

WP0: Inventory and audit

Purpose: Understand the documentation and agree its structure.

- [x] Inventory assistant instructions and relevant specifications.
- [x] Identify duplication, contradictions, obsolete guidance, misplaced implementation detail and document dependencies.
- [x] Agree the document hierarchy.

Status: Complete.

WP1: Consolidate assistant guidance

Purpose: Provide one concise, tool-neutral entry point.

- [x] Create "docs/ASSISTANT_GUIDE.md".
- [x] Retire "AGENTS.md" and "CLAUDE.md".
- [x] Keep only project context, essential expectations and document pointers in the guide.

Status: Complete.

WP2: Retire the shared assistant protocol

Review of "docs/SHARED_ASSISTANT_PROTOCOL.md" concluded that a separate shared protocol was unnecessary. Practical collaboration expectations are covered by the assistant guide and normal task instructions.

- [x] Retire the protocol.

Status: Complete.

WP3: Research principles and editorial guidance

Purpose: Align research and presentation guidance with the agreed project goals and architecture.

Review:

- "docs/RESEARCH_PRINCIPLES.md"
- "docs/TOWNLAND_STORY_SPEC.md"
- Relevant source methods and editorial guidance.

Check that the documents:

- Follow the townland-centred purpose in "RESEARCH_GOALS.md".
- Keep original source material, transcription, normalisation, interpretation and conclusion distinguishable.
- Use local knowledge to inform research and transcription without overriding source evidence.
- Present the best-supported understanding without manufacturing uncertainty.
- Explain material ambiguity plainly.
- Treat family and surname research as useful ways to explore evidence, not prerequisites for townland publication.
- Support accessible storytelling without making the published account a catalogue of records.

The project scope review has established the direction through "RESEARCH_GOALS.md" and "DATA_ARCHITECTURE.md". The previous family-centred assumptions and GEDCOM dependencies should be reconsidered against those documents.

Status: In progress.

WP4: Architecture and specialist specifications

Purpose: Align specialist specifications with the replacement architecture and actual implementation.

The replacement "docs/DATA_ARCHITECTURE.md" has been prepared and adopted as the current architectural reference.

It describes:

- Source-specific acquisition and processing.
- Shared research reference data.
- Townland-centred organisation of research.
- Story as the common publishing interface.
- No requirement for a universal observation model or comprehensive person/family model.

The remaining work is to audit specialist specifications against this architecture and current implementation.

Initial audit findings: 12 December 2026

Data architecture

- The previous architecture contained substantial genealogical and entity-modelling requirements.
- These included a master GEDCOM, comprehensive person and family structures, UUID registries, a separate property model and an assertions store.
- These requirements were not consistent with the simplified research and publishing direction.
- The replacement architecture removes these as foundational requirements.

Gazetteer and places

- Logainm remains the place authority, with Logainm IDs used as place identities.
- The shared place matcher and "data/reference/place_aliases.csv" are current implementation.
- Place aliases are agreed research knowledge, not entries in a proposed/verified workflow.
- The specification still describes older identifier, property and association models that need reassessment.
- The fixed initial geographical scope is outdated.

Story specifications

- The current Story and exploration hub are established.
- "TOWNLAND_STORY_SPEC.md" distinguishes current requirements from historical designs, but needs checking against the latest presentation.
- "STORY_SPEC.md" retains older family-centred and GEDCOM-backed narrative assumptions.
- Family threads and record-source exploration should be assessed as optional publishing capabilities, not architectural prerequisites.

Census/GEDCOM

- "CENSUS_GEDCOM_SPEC.md" describes a substantial person-matching and family-reconstruction process.
- Some census identity-link functionality exists, but this does not establish a foundational person model.
- The specification needs to distinguish implemented capabilities from proposals and optional genealogical research tools.

Audit procedure

Review:

- "docs/GAZETTEER_SPEC.md"
- "docs/TOWNLAND_STORY_SPEC.md"
- "docs/CENSUS_LINKS.md"
- "docs/RESEARCH_PRINCIPLES.md"
- Relevant source methods and publishing specifications.

For each document, establish:

1. What it says the system should do.
2. What the current implementation actually does.
3. Which requirements still serve the agreed research goals.
4. What should be retained, simplified, moved to historical notes or retired.

Distinguish:

- Current implemented capability.
- Current agreed requirement.
- Useful optional capability.
- Historical design or proposal.
- Obsolete or unnecessary complexity.
- Genuine open decisions.

Do not treat every unimplemented proposal as a defect. Do not preserve a design merely because code was once written for it.

Preserve useful source evidence, provenance and research history. Avoid introducing new common models or workflows without a demonstrated need.

Deliverable: An agreed set of specialist documentation changes, with obsolete specifications identified for replacement or retirement.

Status: In progress.

WP5: Decisions and consistency

Purpose: Ensure that the final documentation describes one coherent project.

Review "DECISIONS.md" and all revised documents.

- Distinguish current decisions from superseded history.
- Remove duplicate explanations where the authoritative document is clear.
- Check links, filenames and document references.
- Confirm consistency between research goals, architecture, research principles and specialist specifications.
- Ensure that useful historical rationale is retained without presenting obsolete proposals as current requirements.

Status: Not started.

5. Agreed project decisions and principles

Source eligibility and privacy

The project uses source data that has already met standard genealogical privacy requirements, typically the 100/75/50-year convention.

Do not introduce a second project-specific privacy regime or duplicate those standards with extra screening procedures or validation gates. Check applicable licensing and redistribution conditions separately.

Assistant entry points

The user works through ordinary ChatGPT and Claude mobile/web interfaces. A single tool-neutral assistant guide replaces the former "AGENTS.md" and "CLAUDE.md" entry points.

Research and presentation

Present the best-supported understanding of the evidence. Keep source, transcription, interpretation and conclusion distinct. Explain material uncertainty plainly without artificial certainty or unnecessary qualification.

Local knowledge and transcription

Local knowledge is an important research resource. It can guide transcription, help resolve difficult readings and identify connections between people and places. It informs interpretation but does not override the source.

Family grouping and GEDCOM

Surname is the family grouping. The project does not depend on a GEDCOM; an acquisition protocol may be developed later.

Incremental publication

A townland history should be publishable using the best available research. Comprehensive source coverage, family reconstruction and resolved identities are not prerequisites.

6. Working method and continuity

For each package:

1. Inspect the relevant documents and implementation where necessary.
2. Identify outdated assumptions, contradictions and duplication.
3. Discuss material decisions.
4. Draft agreed changes.
5. Check that necessary guidance and historical rationale remain.
6. Update this record.

An existing document does not need rewriting if it remains accurate and useful.

An assistant with repository access commits to the working branch; otherwise the user makes the changes. The user retains final authority over acceptance and merging.

At the start of a new session, read this file, check the branch and repository state, then read only documents relevant to the next task.

At the end, update status, decisions, files reviewed or changed, unresolved questions and the next action. This is the single continuity record; do not create separate handovers.

7. Progress

Package| Status
WP0: Inventory and audit| Complete
WP1: Assistant guide| Complete
WP2: Shared assistant protocol| Complete
WP3: Research/editorial principles| In progress
WP4: Architecture/specifications| In progress
WP5: Decisions/final consistency| Not started

Done on 12 December 2026 (WP4):

- Replaced "GAZETTEER_SPEC.md" with a description of the current place layer.
- Retired "REQUIREMENTS.md", "WORK_PACKAGES.md" and "IDENTIFIERS.md". Standing rules moved to "ASSISTANT_GUIDE.md".

Implementation issues (outside this cleanup):

- The identifier registry code ("tools/identifiers.py", "data/research/identifier_registry.csv", its test and validator check) is unused: the registry is empty.
- The full Logainm licence wording is on the map index; check the story pages and "README.md" carry it too.

Open for later packages:

- References to the retired "CLAUDE.md" remain in specialist specifications and data schema files (WP5).

- Removed the GEDCOM dependency: tree data, GEDCOM and fact-check tools, their tests and workflow, and the family tree line on map cards. "CENSUS_GEDCOM_SPEC.md" and its workflow note are replaced by "CENSUS_LINKS.md".
- Census matching no longer has an independent accuracy test (it used the tree). Authored family stories have no automated fact check.

- Retired "STORY_SPEC.md" (family stories). Its voice rules still in use are in "TOWNLAND_STORY_SPEC.md" section 4.4.

- Rewrote "TOWNLAND_STORY_SPEC.md" as a short description of the current design and retired "TOWNLAND_STORY_ROLLOUT_SPEC.md".
- Token efficiency: specs state current rules only; history stays in "DECISIONS.md" and git.

Next action: audit the remaining specialist specifications ("MEDIA_SPEC.md", "CIVIL_RECORDS_DERIVED.md", "CIVIL_RECORDS_SESSION.md", "CENSUS_REFRESH.md", "GRIFFITH_VALUATION.md"), then WP3 and WP5.
