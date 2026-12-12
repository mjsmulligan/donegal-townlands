Documentation cleanup

Project: Donegal Townlands
Started: 12 December 2026
Status: In progress

Purpose

Review and simplify the project's agent instructions and supporting documentation.

The aim is to remove duplication, contradictions, obsolete instructions and unnecessary procedural detail, while retaining the research principles, safeguards and decisions that still matter.

The guiding question is:

«Does an agent genuinely need to be told this, or is it simply describing how the project happened to work at some point?»

This document tracks the cleanup itself. It is not a permanent addition to the project's agent instructions.

Working principles

- The repository is the authoritative record of project instructions and decisions.
- Do not rely on conversation history or model memory to establish the current state of this work.
- Preserve the distinction between current instructions, historical decisions and temporary cleanup progress.
- Do not change research data, source records or the publishing engine as part of this exercise.
- Do not remove historical decisions merely to shorten documentation.
- Do not introduce new procedures unless they solve a demonstrated problem.
- The project owner makes the decisions and gives final approval.
- Work incrementally. Complete and review one package before moving to the next.

Work packages

WP0 - Documentation inventory and audit

Establish what documentation exists, its authority and whether it is still needed.

Tasks:

- Inventory agent instruction files and relevant specifications.
- Identify duplication, contradictions and obsolete decisions.
- Identify instructions that describe implementation details rather than enduring principles.
- Identify dependencies and references between documents.
- Propose a clear document hierarchy.
- Establish which documents should be retained, consolidated, revised, relocated or retired.

Deliverables:

- This cleanup control document.
- An audit report with findings and recommendations.
- A proposed document hierarchy.

Status: Not started. The control document is being established first.

WP1 - Consolidate agent entry-point instructions

Simplify "AGENTS.md" and "CLAUDE.md".

Tasks:

- Establish one authoritative set of project instructions.
- Remove duplication and divergence.
- Move specialist guidance into appropriate documents.
- Retain essential research, privacy, licensing and repository safeguards.
- Make it clear where agents should find authoritative guidance.

Deliverables:

- Revised "AGENTS.md".
- Revised "CLAUDE.md".

WP2 - Simplify shared assistant protocol

Review "docs/SHARED_ASSISTANT_PROTOCOL.md".

Tasks:

- Remove unnecessary procedural requirements.
- Retain user authority and final approval.
- Clarify the respective roles of ChatGPT and Claude.
- Simplify handovers and independent review requirements.
- Preserve the requirement for identical copies in Donegal Townlands and the Irish genealogy research repository unless explicitly changed.

Deliverable:

- Revised shared assistant protocol.

WP3 - Research principles and editorial guidance

Review "docs/RESEARCH_PRINCIPLES.md" and story-related specifications.

Tasks:

- Separate fundamental research philosophy from presentation rules.
- Resolve conflicts around uncertainty and disputed evidence.
- Clarify the distinction between source transcription, interpretation and narrative.
- Remove duplicated principles.
- Ensure guidance reflects the current story presentation.

Deliverables:

- Revised research principles.
- Necessary amendments to specialist editorial guidance.

WP4 - Architecture and specialist specification audit

Review the architecture and specialist specifications, including:

- "docs/DATA_ARCHITECTURE.md"
- "docs/GAZETTEER_SPEC.md"
- "docs/TOWNLAND_STORY_SPEC.md"
- "docs/STORY_SPEC.md"
- "docs/CENSUS_GEDCOM_SPEC.md"
- Source-specific methods and publishing specifications.

Tasks:

- Identify designs that were never implemented.
- Identify decisions superseded by later changes.
- Identify unnecessary data structures, statuses and intermediate processes.
- Find specifications describing an older architecture.
- Distinguish genuine outstanding design questions from obsolete material.

Deliverable:

- Updated specifications or recommendations to retire them.

WP5 - Decision register and final consistency review

Review "DECISIONS.md" and all resulting documents.

Tasks:

- Distinguish current decisions from superseded decisions.
- Preserve useful history without presenting it as current instruction.
- Remove duplicated explanations.
- Check that documents agree and their internal references resolve.
- Check that important safeguards have been retained.

Deliverable:

- Clean decision register and final documentation audit.

Working method

Each work package follows the same sequence:

1. Agree the package scope before starting.
2. ChatGPT examines the relevant repository material.
3. ChatGPT prepares complete replacement files or precise amendments.
4. The project owner adds the changes to the working branch.
5. ChatGPT reviews the actual branch changes.
6. Resolve any issues and close the package before proceeding.

Do not assume that a draft prepared in a conversation has been added to the repository. Record its actual status.

No GitHub Issues or additional project-management machinery are required.

Continuity between sessions

This file is the handover point for future conversations.

At the start of a session

1. Read this document first.
2. Check the current repository state, branch and outstanding changes.
3. Identify the current work package and its recorded status.
4. Read the relevant source documents before proposing changes.
5. Continue from the recorded next action. Do not rely on remembered conversation details.

If the repository state cannot be checked, establish that limitation before proceeding.

At the end of a session

Update this document to record:

- Work completed.
- Decisions made or confirmed.
- Files drafted, added to the branch and reviewed.
- Outstanding questions or issues.
- The next specific action.

Keep the handover concise. Do not create a separate session report unless there is a specific reason.

Where information belongs

Information| Authoritative location
Enduring project decisions| "DECISIONS.md"
Permanent agent instructions| "AGENTS.md", "CLAUDE.md" and relevant specialist documents
Research principles| "docs/RESEARCH_PRINCIPLES.md"
Temporary cleanup progress| This document
Historical or superseded decisions| Decision register, clearly identified as such

This document must not become another source of permanent project instructions.

Progress and handover

Current position

- [x] Work package plan agreed.
- [x] Continuity requirements agreed.
- [ ] WP0.1: Add this control document to the working branch.
- [ ] WP0.2: Complete documentation inventory.
- [ ] WP0.3: Complete documentation audit.
- [ ] WP0.4: Agree document hierarchy.

Session log

12 December 2026

- Agreed a six-package documentation cleanup.
- Agreed to work collaboratively with ChatGPT, without Claude implementing these changes.
- Established that the repository must preserve continuity across conversations.
- Prepared this control document as the first deliverable.

Next action

The project owner adds this file to the new working branch. ChatGPT then reviews the actual branch version and begins WP0 by inventorying the repository documentation.
