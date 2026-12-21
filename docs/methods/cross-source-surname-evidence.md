# Cross-source surname evidence specification

Repo location: `docs/methods/cross-source-surname-evidence.md`

Status: approach agreed with the user, 14 December 2026. First implementation: `tools/surname_evidence.py` (section 9).
Scope: all sources. A shared, source-agnostic capability.
Purpose: use locally grounded surname evidence to help resolve ambiguous records, whatever their source.

## 1. Purpose

The aim is an assistant that transcribes and analyses records as an expert local genealogist would, not one that does mechanical handwriting analysis. The image is primary evidence, read with knowledge of the place and its records.

For any record under review, it asks:

1. What other independent record sources are available?
2. How well do they agree with the record under review?
3. How well do they agree with each other?
4. How well does the reading match known local genealogy, history and geography?

Surnames are the first application of this method.

Transcription should be informed by context, not blind.

Human transcribers use their knowledge of local surnames, families, places and records when they meet difficult handwriting or print. Professional transcription often uses frequency tables for this. Automated transcription should have equivalent evidence.

The mechanism assesses how plausible a surname reading is in its local historical context. It is more than a variant lookup.

No source is exempt. Census returns and Griffith's Valuation can be checked by it as well as serve as evidence in it. It applies to new transcriptions and to records already transcribed, including transcriptions published by others.

## 2. Stated assumption and its limits

Barnesmore is an unusually closed community for this purpose. From about 1800 to 1930 families commonly stayed in the same townland and often the same house, some surnames faded and some arrived, but the change is small. This makes local surname evidence unusually strong.

The assumption is limited to Barnesmore and about 1800 to 1930. Test it again before applying the same weight to another area or period.

## 3. Sources and tiers

The mechanism draws on all relevant transcribed project sources: census returns, Griffith's Valuation, Catholic parish registers, civil registration, estate records, school records and other transcribed material. It must not be designed around one source.

Every source can be checked. As evidence, they do not carry equal weight:

| Order | Source | Use |
|---|---|---|
| 1 | Census returns (1901, 1911, 1926) | Primary baseline. Transcriptions have been closely reviewed, though errors remain. Doubtful Griffith's readings are checked against it |
| 2 | Griffith's Valuation | Printed and mostly unambiguous. Clear entries stand on their own and support the sources below. Nearer to the early register years than the census |
| 3 | Parish registers | An additional check, at lower confidence. Often the hardest source to read |

Civil records vary in legibility and are weighed case by case. Other sources are placed when their profiles are written.

A reading that was clear on the image, or later verified, carries more weight than a doubtful one.

## 4. Resolving an ambiguous record

Surname evidence is available from the start. It is not only a check applied afterwards. This replaces the earlier rule that census surname evidence was consulted only after the image reading.

1. Identify the record's townland, parish and approximate period.
2. Have the townland and parish surname list to hand.
3. Read the image.
4. **Clear reading:** transcribe it. No lookup is needed.
5. **Ambiguous reading:** look up the evidence, in the order of section 3, then other independent sources. Ideally several independent sources agree.
6. **No support:** keep the reading the image gives and leave it open.

Rules:

- The image sets the candidates. Context chooses among readings the letters can support and never overrides a clear reading.
- For example, where the letters could be B, R or K and earlier independent sources give McKee, McKee is the reading to take.
- A familiar surname is not forced onto an image that does not support it. Do not smooth incomers or rare names into common ones.
- A surname is not rejected because it has not been seen before. New surnames are possible.

## 4A. Consistency checks across sources

The same evidence can raise questions about records nobody had marked as doubtful. For example, a townland gives one surname in 1901 and 1926 and a near spelling only in 1911.

- Compare surnames by townland. No person or household identity is needed or implied.
- A difference is a question, not a finding. It may be a transcription or enumeration error, a spelling variant, or two different families.
- Check the record image where one exists.
- Never edit source data. Record the flag and its outcome in a separate downstream file.
- Agree a new variant with the user before adding it to `data/reference/surname_variants.csv`.
- Agreement between two sources does not by itself show that the third is wrong.

## 5. Avoiding circular evidence

- A record does not contribute to the evidence for its own reading. This applies to a census or Griffith's record being checked too.
- Unreviewed material from the page or batch being read is excluded by default.
- A reading settled with the help of context is flagged as context-assisted. It is not counted as fresh support for that surname. Readings that were clear on the image count in full.
- A reading settled using a source is not then used to confirm that source.

## 6. Evidence model

- **Frequency:** at townland and parish level, distinguishable by source and period where useful. State the unit. Count census households, not people, so one large household does not outweigh several separate families.
- **Source diversity:** which independent source types support a surname, shown separately from the number of records. One event recorded twice, such as a civil birth and a baptism of the same child, is not two independent events. Say so where it can be told without creating identities.
- **Duplicates:** repeated or derived copies of one record count once.
- **Geography:** whether the surname is established in the townland, present elsewhere in the parish, or rare or unattested. Neighbouring townlands need adjacency data that is not yet defined, so that view waits.
- **Period:** when the surname is attested, where the source allows.
- **Variants:** from `data/reference/surname_variants.csv`. Keep the form each source gives. Similar spelling does not by itself make two surnames the same.

## 7. Presentation of results

A short evidence summary, not an unexplained list of names: surname and recognised variants, townland and parish counts, source types, distribution, period. It lets candidate readings be compared and does not choose one. Each figure can be traced to the underlying records.

## 8. Data integrity and limits

- Build on the shared data in `data/reference/`. No parallel reference system and no separate variant files.
- Source transcriptions stay unchanged. Evidence, interpretation and conclusion stay distinct.
- No person identities or kinship are created from shared surnames. Frequency is not proof that a record belongs to a family.
- Coverage is uneven by source, period and townland. Absence does not establish historical absence: a name may have gone by 1901.
- Show these limits. Do not present results as probabilities.

Source profiles say how to apply this mechanism and keep their own image-reading, transcription and validation steps. They do not build separate surname frequency tables.

## 9. Current position

`tools/surname_evidence.py` implements the mechanism over the census, the Griffith's index, both parish registers and image-read civil records:

- `lookup "<townland>"` lists the surnames held there. Add candidate readings to compare them, and `--exclude REF` for the record, page or batch under review.
- `check` writes `data/processed/surname_evidence_review.csv`, the cross-source differences. Decisions entered in `status` and `note` are kept.
- `trial` tests the evidence against adjudicated Tawnawilly readings.

Not yet covered:

- Context-assisted readings cannot be excluded until each source's `SCHEMA.md` says how they are flagged.
- A census row the place layer cannot place (Donegal town streets, spellings awaiting review) counts for its civil parish only. Town streets need their own handling.
- One event recorded in two sources is not recognised as one event.
- Neighbouring townlands, estate and school records.
- A difference is listed only where two other sources agree for the same townland, and by spelling likeness, not letter shapes.

`tools/civil_add.py` prints `evidence_line` for each new surname no dictionary row holds, and `place_leads` (candidate townlands for a residence that matches none, ranked by the person's surname held there) at the dry run.

`tools/register_surname_check.py` (method section 4A) still screens whole registers. Both tools leave out census rows of another DED, such as Magheraclogher in the Clogher files, using `attach_census.row_in_ded`.

## 10. Acceptance criteria

1. Aggregates evidence from several source types, with townland and parish views.
2. Shows frequency separately from source diversity, with the unit stated.
3. Keeps original surname forms and supports recognised variants.
4. Traces to the underlying records.
5. Excludes the target record, unreviewed material and context-assisted readings.
6. Is available from the start of transcription and supports comparing readings without deciding them.
7. Checks records from any source, census and Griffith's included, and lists cross-source spelling differences for review without changing source data.
8. **Trial:** run on Tawnawilly readings already adjudicated, with those records excluded from the evidence, including some rare and incoming surnames, and report where it helped and where it misled.
