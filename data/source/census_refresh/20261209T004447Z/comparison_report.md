# Census refresh 20261209T004447Z (1901, 1911, 1926)

- Acquired (UTC): 2026-12-09T00:44:47Z
- Source: https://api-census.nationalarchives.ie/census/query/census-records.csv; https://c26-api.nationalarchives.ie/api/census/query_c26a/census-records.csv
- Files replaced in the repository: yes
- Source: National Archives of Ireland census, CC BY 4.0. The CSVs are saved as supplied by NAI.
- This report is an audit aid. It does not modify any data.

- New acquisitions: 3. Refreshes of held files: 0.

## Summary

| Year | DED | Logainm ID | Previous records | New records | Added | Removed | Changed | of which serialisation only | Unchanged | Bytes identical | Status | Acquisition |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1901 | Ballintra | 1372410;1372411 | 0 | 2627 | 2627 | 0 | 0 | 0 | 0 | n/a | passed | new |
| 1911 | Ballintra | 1372410;1372411 | 0 | 2478 | 2478 | 0 | 0 | 0 | 0 | n/a | passed | new |
| 1926 | Ballintra | 1372410;1372411 | 0 | 2041 | 2041 | 0 | 0 | 0 | 0 | n/a | passed | new |

Rows are matched on the record ID (`a_id` for 1926, `id` for 1901 and 1911) and compared on the columns both files have. The previous snapshots were written through pandas, which wrote the text `nan` for blanks and wrote whole numbers as floats (`70.0`). NAI's own file has neither. A difference that is only that is labelled serialisation only. Every other difference is labelled substantive and is a difference between the two NAI releases (or, for a column GRA changed, between GRA's version and NAI's), which is what to review.

## Ballintra 1901

DEDs in the file: Ballintra (2627)
NAI's response also held 2478 rows of the other census year, which are not in this file.

New acquisition: 2627 records, no earlier file to compare with.

## Ballintra 1911

DEDs in the file: Ballintra (2478)
NAI's response also held 2627 rows of the other census year, which are not in this file.

New acquisition: 2478 records, no earlier file to compare with.

## Ballintra 1926

DEDs in the file: Ballintra Rural (1033), Ballintra Town (1008)

New acquisition: 2041 records, no earlier file to compare with.

