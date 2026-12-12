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

**Status:** In progress.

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

Review:
- `docs/DATA_ARCHITECTURE.md`
- `docs/GAZETTEER_SPEC.md`
- `docs/TOWNLAND_STORY_SPEC.md`
- `docs/STORY_SPEC.md`
- `docs/CENSUS_GEDCOM_SPEC.md`
- Relevant source methods and publishing specifications.

Identify unimplemented designs, superseded assumptions, unnecessary structures/statuses/processes, outdated architecture descriptions and genuine open decisions. Preserve useful evidence and provenance; challenge complexity that no longer serves a practical purpose. Check specifications against current implementation rather than assuming they describe working functionality.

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
