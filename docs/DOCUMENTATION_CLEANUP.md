# Documentation Cleanup

**Project:** Donegal Townlands  
**Branch:** `doc_cleanup`  
**Purpose:** Simplify and consolidate project documentation and assistant guidance without changing research data, the publishing system or underlying project architecture.

## 1. Objectives

Make the project's documentation accurate, concise and useful.

- Establish a clear hierarchy of project instructions and specialist documentation.
- Remove duplication and contradictions.
- Retire instructions that describe superseded approaches.
- Separate enduring research principles from implementation details.
- Reduce unnecessary procedural requirements.
- Help assistants understand the current project without reconstructing its history.

The guiding test for every instruction is:

> Does an assistant genuinely need to be told this, or is it simply describing how the project happened to work at some point?

## 2. Working principles

1. **Keep what is useful.** Do not remove important research principles or technical guidance simply to shorten documents.
2. **Prefer one authoritative source.** Avoid repeating the same instruction across multiple files.
3. **Separate principles from implementation.** General guidance explains what matters; specialist specifications explain how particular systems work.
4. **Reflect the current project.** Historical decisions should not remain active instructions by accident.
5. **Avoid unnecessary process.** Do not introduce approval stages, status systems or reviews without a demonstrated need.
6. **Preserve user authority.** Material research, editorial and architectural decisions remain subject to the project owner's approval.
7. **Work incrementally.** Review and agree each package before moving to the next.

## 3. Scope and boundaries

This work covers project documentation, assistant guidance and related specifications. It does not include:

- Changes to research data or source records.
- Changes to the publishing engine or application code.
- New research or transcription work.
- Implementation work disguised as documentation cleanup.
- Deleting historical decisions simply to make documents shorter.
- Introducing GitHub Issues, recurring reviews or other project-management machinery.

Record genuine implementation problems separately rather than fixing them as part of this exercise.

## 4. Work packages

### WP0 — Documentation inventory and audit

**Purpose:** Understand the existing documentation and agree its structure before changing it.

- [x] WP0.1 Create this cleanup control document.
- [x] WP0.2 Inventory assistant instruction files and relevant specifications.
- [x] WP0.3 Identify duplication, contradictions, obsolete decisions, implementation detail in general instructions and document dependencies.
- [ ] WP0.4 Agree the document hierarchy and record the audit recommendations.

**Deliverable:** An audit and recommended document structure.

### WP1 — Consolidate assistant guidance

**Purpose:** Establish one concise, tool-neutral guide for assistants.

The user works with the ordinary ChatGPT and Claude mobile/web interfaces, not Claude Code, Codex or other repository-aware coding agents. The special `AGENTS.md` and `CLAUDE.md` entry points therefore do not provide the intended benefit.

Agreed direction:

- Create one tool-neutral guide at `docs/ASSISTANT_GUIDE.md`.
- Retire `AGENTS.md` and `CLAUDE.md` rather than keeping one as a pointer to the other.
- Use explicit task prompts to direct assistants to the guide and any relevant project documents.
- Keep the guide concise: project context, essential working expectations and pointers to authoritative documents.
- Move research principles, collaboration rules, source methods and technical detail to their proper documents.

The guide must not become another place where specialist rules are duplicated.

**Deliverable:** A concise `docs/ASSISTANT_GUIDE.md`; retire the two special entry-point files.

### WP2 — Simplify the shared assistant protocol

**Purpose:** Make collaboration between ChatGPT and Claude straightforward and proportionate.

Review `docs/SHARED_ASSISTANT_PROTOCOL.md`.

Consider removing unnecessary procedural requirements while retaining:
- User authority and final approval.
- Clear division of work where it is useful.
- Protection against overwriting or silently changing another person's work.
- Practical review and handover arrangements.

The current protocol's requirements for parallel-agent coordination, repeated independent review and cross-repository synchronisation should be tested against how the project is actually worked on.

Preserve identical copies across the two repositories unless a different arrangement is explicitly agreed.

**Deliverable:** A simpler shared assistant protocol.

### WP3 — Research principles and editorial guidance

**Purpose:** Make the research philosophy clear and consistent with current practice.

Review:
- `docs/RESEARCH_PRINCIPLES.md`
- Story-related editorial and presentation specifications.

Clarify the distinction between:
- Original source material and transcription.
- Recorded information and interpretation.
- Evidence and research conclusions.
- Research uncertainty and the presentation of a coherent account.

The current approach is to present the best-supported understanding of the evidence, making material uncertainty visible in plain language. Do not conceal uncertainty, manufacture doubt or turn unresolved research questions into speculative narrative.

**Deliverable:** Concise research principles and any necessary specialist amendments.

### WP4 — Architecture and specialist specification audit

**Purpose:** Check that technical documentation describes the system as it exists and supports the current research approach.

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
- Genuine outstanding decisions.

The project's working model is a practical three-stage process: intelligent source acquisition; source processing that uses local knowledge and shared matching; and presentation of the best-supported understanding. Avoid status machinery or review gates that obstruct seeing and assessing the research.

Distinguish useful evidence and provenance from complexity that no longer serves a practical purpose.

**Deliverable:** Updated specifications or recommendations to retire them.

### WP5 — Decision register and final consistency review

**Purpose:** Ensure the final documentation presents a coherent account of the current project.

Review `DECISIONS.md` and documents changed in earlier packages.

- Distinguish current decisions from superseded decisions.
- Preserve useful history without treating it as current instruction.
- Remove duplicated explanations.
- Check document references, links and file paths.
- Confirm important research principles and safeguards remain intact.
- Check consistency across the guide, principles, protocol and specialist specifications.

**Deliverable:** A cleaned decision register and final documentation audit.

## 5. Agreed principles and decisions

### Privacy and source eligibility

The project uses source data that has already met standard genealogical privacy requirements, typically the 100/75/50-year convention.

There is no need to add a second, project-specific privacy regime or duplicate those standards with extra screening procedures, validation gates or exclusion rules. Documentation should state the source-eligibility principle clearly and concisely, without creating additional privacy machinery.

### Assistant entry points

The project is used through ordinary ChatGPT and Claude mobile/web interfaces. Special entry-point files intended for coding-agent environments are not part of the working process. Replace them with one tool-neutral assistant guide and retire both `AGENTS.md` and `CLAUDE.md`.

### Research and presentation

Present the best-supported understanding of the evidence. Preserve the distinction between source, transcription, interpretation and conclusion, and express material uncertainty plainly. Avoid artificial certainty as well as unnecessary qualification and process.

## 6. Proposed document hierarchy

This is the working recommendation for WP0.4, to be confirmed before WP1 begins.

| Information | Authoritative location |
|---|---|
| Concise, tool-neutral assistant context and pointers | `docs/ASSISTANT_GUIDE.md` |
| Research philosophy and evidence principles | `docs/RESEARCH_PRINCIPLES.md` |
| ChatGPT/Claude collaboration | `docs/SHARED_ASSISTANT_PROTOCOL.md` |
| Current project decisions and decision history | `DECISIONS.md` |
| Technical architecture | Relevant architecture specification |
| Source-specific procedures and transcription methods | Relevant source method or specification |
| Story and editorial presentation | Relevant story specification |
| Cleanup progress and continuity | This document |

Avoid copying substantial explanations into multiple documents. Other documents should refer to the authoritative location.

## 7. Working method

Work through the packages in order. For each package:

1. Inspect the existing files and relevant references.
2. Identify problems and proposed changes.
3. Discuss material decisions before drafting replacements.
4. Draft revised content for review.
5. Check that necessary principles and safeguards are preserved.
6. Record the outcome and update this document.

An old document does not automatically need rewriting. Retain material that remains accurate and useful.

The project owner makes the branch changes and retains final authority over acceptance and merging.

## 8. Continuity and progress record

This document is the single working record for the cleanup.

At the beginning of each new session:

1. Read this document first.
2. Check the current branch and repository state.
3. Read relevant existing documentation before proposing changes.
4. Resume from the recorded next action.

At the end of each session, update package status, decisions, files reviewed or changed, unresolved questions and the next specific action. Do not create separate handover documents.

## 9. Progress

| Package | Status |
|---|---|
| WP0 — Inventory and audit | In progress; WP0.1–0.3 complete |
| WP1 — Assistant guide | Not started |
| WP2 — Shared assistant protocol | Not started |
| WP3 — Research and editorial principles | Not started |
| WP4 — Architecture and specialist specifications | Not started |
| WP5 — Decision register and final review | Not started |

### Work completed

**WP0.1 — Complete**

Created this cleanup control document on branch `doc_cleanup`.

**WP0.2 — Complete**

Inventoried the repository's assistant instruction files and relevant Markdown documentation. The only general assistant entry-point files are `AGENTS.md` and `CLAUDE.md`. The inventory also identified the principal research, architecture, story, source-method and operational documents for subsequent review.

**WP0.3 — Complete**

Compared the two entry-point files and audited their content against the existing documentation.

Main findings:
- The files substantially duplicate one another but have diverged; `CLAUDE.md` contains more recent and extensive material.
- Repository setup instructions aimed at Claude coding environments do not match the user's actual mobile/web workflow.
- Both files contain extensive implementation detail that belongs in specialist documentation, not general assistant instructions.
- Important guidance is duplicated across the entry points and existing research, story and architecture documents.
- Some story instructions are too absolute about uncertainty and conflict with the current approach to presenting disputed readings.
- Some matching and workflow rules need to be checked against current implementation and decisions rather than copied wholesale into a new guide.
- The privacy material is more elaborate than necessary. The agreed source-eligibility standard should be stated once; no additional project-specific privacy regime is required.

The agreed direction is to retire both special entry-point files and create one concise, tool-neutral `docs/ASSISTANT_GUIDE.md`.

### Outstanding questions

No outstanding question currently blocks the proposed document hierarchy. Confirm the hierarchy in WP0.4 before drafting the new guide.

### Next action

**WP0.4 — Confirm the proposed document hierarchy and close the audit.**

Once agreed, update the package status and begin WP1 by drafting `docs/ASSISTANT_GUIDE.md` from the audited material, not by mechanically merging the two existing entry-point files.
