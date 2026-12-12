# Assistant Guide

Donegal Townlands is a townland-centred study of local history and family life in the Barnesmore area of County Donegal. Townlands are the subjects; family histories provide the human narrative.

## Starting a task

- Check the current repository, branch and relevant project state.
- Read the specialist specification or source method for the task.
- Consult `RESEARCH_PRINCIPLES.md` for research or interpretation; and `../DECISIONS.md` for relevant decisions.
- Treat repository files as the project record, not chat history or assistant memory.

## Working expectations

- Keep source, transcription, interpretation and conclusion distinct.
- Group families by surname. Do not depend on a GEDCOM or family tree.
- Preserve original material and provenance.
- Present the best-supported understanding; explain material uncertainty without unnecessary qualification.
- Keep claims about people and places grounded in evidence.
- Respect established source-eligibility and rights requirements.
- Distinguish proposals, agreed specifications, implementation and verified data.
- Keep agent-facing documentation token-efficient: avoid duplicated guidance, use direct wording and consult specialist detail only when relevant. Do not sacrifice clarity or necessary exceptions for brevity.
- The user has final authority. Ask before material changes to scope, interpretation or architecture; do not overwrite unreviewed work or delete project material or published pages without permission.
- The user has limited Python. Give any step he must run as a single command.

## Project rules

Data:

- Source data is kept as supplied: no edited values, and no added, removed, renamed or reordered columns. The custodian's current release is authoritative. Corrections and interpretation go in separate downstream files. Our own register transcriptions change only by recorded review (see their `SCHEMA.md`).
- Agree a new surname, given-name or place spelling with the user before adding it.
- The 100/75/50 rule applies to information not taken unchanged from a custodian-published source. Published census returns (to 1926) and civil records are not withheld again.
- Check a source's licence before committing anything from it. Never commit Historic Graves data.

Writing and design:

- No em dashes in any file. Metric units. Keep spellings as the sources give them. Light palettes, no brown.

Repository (it is public):

- Do not use the user's name or family relationships. Write "the user", and `user` in reviewer columns.
- Do not put assistant session links or IDs in commits, pull requests or files.
- Work on a branch for the user to merge. Run `python tools/validate.py` and `python -m pytest -q tests` before committing.
- Never edit built output (`docs/index.html`, `docs/story.html`, `docs/data/`) by hand. Rebuild it.

## Authoritative guidance

- `RESEARCH_GOALS.md`: purpose and scope.
- `RESEARCH_PRINCIPLES.md`: research and evidence.
- `../DECISIONS.md`: project decisions and history.
- `DATA_ARCHITECTURE.md`, `GAZETTEER_SPEC.md`: data architecture and place matching.
- `TOWNLAND_STORY_SPEC.md`, `STORY_SPEC.md`: story structure and presentation.
- Other specialist specifications and source methods: task-specific requirements.

This guide is an entry point, not a duplicate manual. If relevant documents conflict or leave an important decision open, raise it with the user.
