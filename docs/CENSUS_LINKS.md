# Census links

Following one person through the 1901, 1911 and 1926 returns. This is optional research: stories and townland publication do not depend on it. Families are grouped by surname whether or not any link exists.

## Rules

- Every link is a proposal until the user accepts it. Only accepted links are used.
- Source rows are never edited. A link joins two observation IDs and records status, reviewer and date.
- Matching is within one DED. Surnames match when identical or in one family in `data/reference/surname_variants.csv`. Given names match when identical or listed in `data/reference/given_name_variants.csv`. The user verifies both references.
- Townlands are compared on the original value. Upper, Lower and other suffixes are never merged.
- An unlinked row means nothing: do not infer death or emigration.
- Women who change surname on marriage are low confidence.

Thresholds are in `data/reference/census_link_config.json`. Accepted and rejected links are in `data/research/associations/census_links.csv`.

## Commands

| Command | Does |
|---|---|
| `python tools/census_links.py propose` | Writes review files of proposed links to `data/processed/census_links/` |
| `python tools/census_review.py <townland>` | Builds a review page |
| `python tools/census_links.py accept <file>` | Records the user's decisions |
| `python tools/census_links.py calibrate` | Reports how often each confidence band was accepted |
