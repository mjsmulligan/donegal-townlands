# Documentation Cleanup

**Project:** Donegal Townlands  
**Branch:** `doc_cleanup`  
**Purpose:** Make project documentation accurate, concise and useful without changing research data, application code or project architecture.

## Objectives and working rules

- Give each instruction one authoritative home; link rather than repeat.
- Keep general principles separate from specialist procedures and implementation detail.
- Remove obsolete or contradictory active guidance while preserving useful decision history.
- Avoid unnecessary process, status machinery and review gates.
- Preserve the user's authority over material research, editorial and architectural decisions.
- Optimise agent-facing documentation for both clarity and token efficiency: minimise duplicated context, use direct instructions and load specialist detail only when relevant. Do not compress so far that meaning or exceptions become ambiguous.
- Work incrementally; agree material changes before replacing documents.

**Test for each passage:** Does an assistant need this instruction here, or is it duplicated, historical, or better placed elsewhere?

## Scope

Included: assistant guidance, collaboration protocol, research/editorial principles, decisions and specialist documentation.

Excluded:
- Research data, source records, new research or transcription.
- Publishing engine, application code or architecture implementation.
- Deleting useful history merely to shorten documents.
- GitHub Issues, recurring reviews or other project-management machinery.

Record genuine implementation problems separately.

## Document hierarchy

| Subject | Authoritative document |
|---|---|
| Assistant entry point | `docs/ASSISTANT_GUIDE.md` |
| Research and evidence principles | `docs/RESEARCH_PRINCIPLES.md` |
| Assistant collaboration | `docs/SHARED_ASSISTANT_PROTOCOL.md` |
| Decisions and history | `DECISIONS.md` |
| Architecture, data and places | Relevant architecture/specification documents |
| Source procedures and transcription | Relevant source methods |
| Story and editorial presentation | Relevant story specifications |
| Cleanup continuity | This document |

The assistant guide is a routing page, not a second manual. Other documents should refer to the authoritative location rather than reproduce its content.

## Work packages

### WP0 — Inventory and audit

**Purpose:** Understand the documentation and agree its structure.

- [x] Inventory assistant instructions and relevant specifications.
- [x] Identify duplication, contradictions, obsolete guidance, misplaced implementation detail and document dependencies.
- [x] Agree the document hierarchy.

**Outcome:** Complete. Audit findings are recorded below.

### WP1 — Consolidate assistant guidance

**Purpose:** Provide one concise, tool-neutral entry point.

- [x] Create `docs/ASSISTANT_GUIDE.md`.
- [x] Retire `AGENTS.md` and `CLAUDE.md`; do not retain one as a pointer to the other.
- Direct assistants to the guide and task-relevant documents through explicit task prompts.
- Keep only project context, essential expectations and document pointers in the guide.

**Status:** Complete

### WP2 — Retire the shared assistant protocol

Review `docs/SHARED_ASSISTANT_PROTOCOL.md`. Retain practical collaboration, user authority, protection against overwriting work, and useful review/handover guidance. Remove requirements that do not match actual practice, including unnecessary parallel-agent coordination, repeated independent review or cross-repository synchronisation. Preserve identical copies across repositories unless otherwise agreed.

After review agreed to retire the protocol. 
- [x] Retire protocol

### WP3 — Research principles and editorial guidance

Review `docs/RESEARCH_PRINCIPLES.md` and story-related guidance. Clarify the boundaries between source material, transcription, interpretation and conclusion, and between research uncertainty and presentation. Present the best-supported understanding; make material uncertainty clear without concealing it, manufacturing doubt or turning open questions into speculative narrative.

### Scope review identified by WP3

Review of the research principles exposed a broader question about project scope. The project has evolved towards a simpler, townland-centred model in which surname-based research is a practical way to organise evidence, while reconstructing individual families and relationships is optional rather than a prerequisite.

This has implications beyond documentation, potentially affecting the research workflow, data architecture and story presentation. It should be considered as a separate, deliberate scope review before further architectural changes are made.

The scope review should establish the minimum research and publishing model the project needs, identify which genealogical capabilities remain useful, and distinguish essential functionality from optional enrichment and unnecessary complexity.

This work is outside the original documentation cleanup and is postponed for separate consideration. WP3 remains open and should resume once the scope review has established the direction.

### WP4 — Architecture and specialist specifications

WP4 — Architecture and specialist specifications

Purpose: Audit the architecture and specialist specifications against current implementation and the project's present direction.

WP4 initial findings — 2026-12-12

The first review identified several areas requiring closer examination.

Data architecture ("DATA_ARCHITECTURE.md")

- The place-first, evidence-incremental principle remains consistent with the project's direction.
- The architecture describes a substantial genealogical model, including people, families, a master GEDCOM, UUIDs and an identifier registry.
- It also proposes a separate property model and an assertions store.
- These structures need to be assessed against actual implementation and the minimum requirements of townland research.

Gazetteer ("GAZETTEER_SPEC.md")

- The place-first model appears sound.
- Review whether the proposed structures and matching procedures are proportionate to the project's needs.

Story specifications ("TOWNLAND_STORY_SPEC.md", "STORY_SPEC.md")

- The current Story and exploration hub are established, but the specification retains extensive historical designs.
- Family threads, surname groupings and family-oriented narrative assumptions need examination.
- Historical design material should be distinguished clearly from current requirements.

Census/GEDCOM ("CENSUS_GEDCOM_SPEC.md")

- The specification describes a substantial person-matching and family-reconstruction process.
- Its continuing value and its dependence on family-oriented storytelling need assessment.

These are audit findings, not decisions to remove the relevant capabilities. Their wider implications are reserved for the project scope review.

Next step: Continue with a section-by-section diagnostic review of "DATA_ARCHITECTURE.md", checking documented proposals against implementation and current research needs.

Review:

- "docs/DATA_ARCHITECTURE.md"
- "docs/GAZETTEER_SPEC.md"
- "docs/TOWNLAND_STORY_SPEC.md"
- "docs/STORY_SPEC.md"
- "docs/CENSUS_GEDCOM_SPEC.md"
- Relevant source methods and publishing specifications.

Identify:

- Designs that are unimplemented, superseded or no longer needed.
- Assumptions that depend on extensive family reconstruction or person-level identity matching.
- Structures, identifiers, statuses and processes whose complexity may not be justified.
- Differences between documented requirements and actual implementation.
- Genuine open decisions and dependencies between specifications.

Working boundary: The initial review is diagnostic. Do not remove capabilities, redesign data structures or rewrite specifications where the decision depends on the wider project scope review. Record those findings for that review instead.

The review should distinguish essential capabilities, useful optional capabilities and potentially unnecessary complexity. Preserve useful source evidence, provenance and research history.

Deliverable: A concise audit of findings and recommendations, with proposed document changes or retirement clearly identified. Material architectural changes remain subject to agreement on project scope.

### WP5 — Decisions and consistency

Review `DECISIONS.md` and all revised documents. Distinguish current decisions from superseded history; remove duplicate explanations; check links and references; confirm that important principles and safeguards remain consistent.

## Agreed project decisions

### Source eligibility

The project uses source data that has already met standard genealogical privacy requirements, typically the 100/75/50-year convention. Do not add a second project-specific privacy regime or duplicate those standards with extra screening procedures or validation gates. Check applicable licensing and redistribution conditions separately.

### Assistant entry points

The user works through ordinary ChatGPT and Claude mobile/web interfaces, not coding-agent environments. Replace the special `AGENTS.md` and `CLAUDE.md` entry points with one tool-neutral guide and retire both files.

### Research and presentation

Present the best-supported understanding of the evidence. Keep source, transcription, interpretation and conclusion distinct. Explain material uncertainty plainly without artificial certainty or unnecessary qualification.

## Audit findings

- `AGENTS.md` and `CLAUDE.md` substantially duplicate one another but have diverged; `CLAUDE.md` contains more recent and extensive material.
- Coding-environment setup instructions do not match the user's mobile/web workflow.
- Both entry points contain implementation detail better suited to specialist documents.
- Important guidance is repeated across entry points and research, story and architecture documents.
- Some story instructions are too absolute about uncertainty and conflict with current presentation practice.
- Matching and workflow rules need checking against current decisions and implementation, not copying wholesale.
- The privacy material was more elaborate than needed; the agreed source-eligibility principle is recorded above.

## Working method and continuity

For each package: inspect relevant files; identify issues; discuss material decisions; draft changes; check that necessary guidance remains; update this record. An existing document does not need rewriting if it remains accurate and useful.

The user makes repository changes and retains final authority over acceptance and merging. Do not assume ChatGPT can push changes.

At the start of a new session, read this file, check the branch/repository state, then read only the documents relevant to the next task. At the end, update status, decisions, files reviewed/changed, unresolved questions and the next action. This is the single continuity record; do not create separate handovers.

## Progress

| Package | Status |
|---|---|
| WP0 — Inventory and audit | Complete |
| WP1 — Assistant guide | Complete |
| WP2 — Shared assistant protocol | Complete |
| WP3 — Research/editorial principles | Postponed |
| WP4 — Architecture/specifications | Not started |
| WP5 — Decisions/final consistency | Not started |
