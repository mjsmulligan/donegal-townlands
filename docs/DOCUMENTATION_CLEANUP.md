# Documentation Cleanup

**Project:** Donegal Townlands  
**Branch:** `doc_cleanup`  
**Purpose:** Simplify and consolidate project documentation and agent instructions without changing the research data, publishing system or underlying project architecture.

## 1. Objectives

The aim is to make the project's documentation accurate, concise and useful.

In particular:

- Establish a clear hierarchy of project instructions and specialist documentation.
- Remove duplication and contradictions.
- Retire instructions that describe superseded approaches.
- Separate enduring research principles from implementation details.
- Reduce unnecessary procedural requirements.
- Ensure agents can understand the current project without having to reconstruct its history.

The guiding test for every instruction is:

> Does an agent genuinely need to be told this, or is it simply describing how the project happened to work at some point?

## 2. Working principles

1. **Keep what is useful.** Do not remove important research principles, safeguards or technical guidance simply to shorten documents.
2. **Prefer one authoritative source.** Avoid repeating the same instruction across multiple files.
3. **Separate principles from implementation.** General instructions should explain what matters; specialist specifications should explain how particular systems work.
4. **Reflect the current project.** Historical decisions should not accidentally remain active instructions.
5. **Avoid unnecessary process.** Do not introduce new approval stages, status systems, reviews or project-management procedures without a demonstrated need.
6. **Preserve user authority.** Material research, editorial and architectural decisions remain subject to the project owner's approval.
7. **Make changes incrementally.** Review and agree each package before moving to the next.

## 3. Scope and boundaries

This work covers project documentation, agent instructions and related specifications.

It does not include:

- Changes to research data or source records.
- Changes to the publishing engine or application code.
- New research or transcription work.
- Implementation work disguised as documentation cleanup.
- Deleting historical decisions simply to make the documentation shorter.
- Introducing GitHub Issues, recurring reviews or other project-management machinery.

If the documentation review identifies a genuine implementation problem, record it separately rather than attempting to fix it as part of this exercise.

## 4. Work packages

### WP0 — Documentation inventory and audit

**Purpose:** Understand the existing documentation before changing it.

- [x] WP0.1 Create this cleanup control document.
- [ ] WP0.2 Inventory agent instruction files and relevant specifications.
- [ ] WP0.3 Identify duplication, contradictions, obsolete decisions, implementation details in general instructions and dependencies between documents.
- [ ] WP0.4 Propose a clear document hierarchy.

**Deliverable:** An audit report and recommended document structure.

### WP1 — Consolidate agent entry-point instructions

**Purpose:** Establish one clear, authoritative set of project instructions.

Review and simplify:

- `AGENTS.md`
- `CLAUDE.md`

The revised instructions should:

- Establish the essential project context and working principles.
- Retain important research, privacy, licensing and repository safeguards.
- Direct agents to specialist documentation where necessary.
- Remove duplicated material and unnecessary implementation detail.
- Avoid conflicting instructions between agent entry points.

**Deliverable:** Revised `AGENTS.md` and `CLAUDE.md`.

### WP2 — Simplify the shared assistant protocol

**Purpose:** Make collaboration between ChatGPT and Claude straightforward and proportionate.

Review:

- `docs/SHARED_ASSISTANT_PROTOCOL.md`

Consider:

- Removing unnecessary procedural requirements.
- Retaining user authority and final approval.
- Clarifying the respective roles of ChatGPT and Claude.
- Simplifying handovers and independent review requirements.
- Making coordination and cross-repository synchronisation proportionate to the task.

Preserve identical shared protocol copies across the two repositories unless a different arrangement is explicitly agreed.

**Deliverable:** A revised shared assistant protocol.

### WP3 — Research principles and editorial guidance

**Purpose:** Make the project's research philosophy clear and consistent with current practice.

Review:

- `docs/RESEARCH_PRINCIPLES.md`
- Story-related editorial and presentation specifications.

Clarify the distinction between:

- Original source material and transcription.
- Recorded information and interpretation.
- Evidence and research conclusions.
- Research uncertainty and the presentation of a coherent account.

Ensure guidance reflects the current townland-centred approach and story presentation.

Material uncertainty should not be concealed, but neither should the documentation impose artificial doubt or unnecessary qualification.

**Deliverable:** Concise research principles and any necessary specialist amendments.

### WP4 — Architecture and specialist specification audit

**Purpose:** Check that technical documentation describes the system as it actually exists and supports the current research approach.

Review:

- `docs/DATA_ARCHITECTURE.md`
- `docs/GAZETTEER_SPEC.md`
- `docs/TOWNLAND_STORY_SPEC.md`
- `docs/STORY_SPEC.md`
- `docs/CENSUS_GEDCOM_SPEC.md`
- Source-specific methods and publishing specifications.

Identify:

- Designs that were never implemented.
- Superseded assumptions and workflows.
- Unnecessary data structures, statuses and intermediate processes.
- Specifications describing an earlier architecture.
- Genuine outstanding decisions that still need to be made.

Distinguish useful technical safeguards from complexity that no longer serves a practical purpose.

**Deliverable:** Updated specifications or recommendations to retire them.

### WP5 — Decision register and final consistency review

**Purpose:** Ensure the final documentation presents a coherent account of the current project.

Review `DECISIONS.md` and the documents changed in earlier packages.

- Distinguish current decisions from superseded decisions.
- Preserve useful historical context without treating it as current instruction.
- Remove duplicated explanations.
- Check document references, links and file paths.
- Confirm that important safeguards and research principles remain intact.
- Check consistency across agent instructions, principles and specialist specifications.

**Deliverable:** A cleaned decision register and final documentation audit.

## 5. Where information belongs

| Information | Authoritative location |
|---|---|
| Permanent project instructions | `AGENTS.md` |
| Claude-specific entry-point guidance | `CLAUDE.md` |
| Research philosophy and evidence principles | `docs/RESEARCH_PRINCIPLES.md` |
| ChatGPT/Claude collaboration | `docs/SHARED_ASSISTANT_PROTOCOL.md` |
| Project decisions and their history | `DECISIONS.md` |
| Technical architecture | Relevant architecture specification |
| Source-specific procedures | Relevant source method or specification |
| Story and editorial presentation | Relevant story specification |
| Documentation cleanup progress | This document |

Avoid copying substantial explanations into multiple documents. Where another document needs the information, use a reference to its authoritative location.

## 6. Working method

Work through the packages in order.

For each package:

1. Inspect the existing files and relevant references.
2. Identify the problems and proposed changes.
3. Discuss material decisions before drafting replacements.
4. Draft the revised content for review.
5. Check that the changes preserve necessary principles and safeguards.
6. Record the outcome and update this document.

Do not assume that a document needs rewriting simply because it is old. Retain material that remains accurate and useful.

The project owner will make the changes to the branch and retain final authority over acceptance and merging.

## 7. Continuity and progress record

This document is the single working record for the cleanup.

At the beginning of each new session:

1. Read this document first.
2. Check the current branch and repository state.
3. Read the relevant existing documentation before proposing changes.
4. Resume from the recorded next action.

At the end of each session, update:

- Work package status.
- Decisions made.
- Files drafted, changed or reviewed.
- Unresolved questions.
- The next specific action.

Do not create separate handover documents.

## 8. Progress

| Package | Status |
|---|---|
| WP0 — Inventory and audit | In progress |
| WP1 — Agent instructions | Not started |
| WP2 — Shared assistant protocol | Not started |
| WP3 — Research and editorial principles | Not started |
| WP4 — Architecture and specialist specifications | Not started |
| WP5 — Decision register and final review | Not started |

### Session log

**WP0.1 — Complete**

Created the documentation cleanup control document on branch `doc_cleanup`. The file is the agreed continuity mechanism for the work.

### Outstanding questions

None currently recorded.

### Next action

**WP0.2 — Inventory the agent instruction files and relevant project specifications.**

Inspect the current repository documentation, identify the files and their roles, and record the inventory before proposing changes. Do not begin rewriting documents as part of this step.
