# Census refresh 20261204T124735Z (1901, 1911, 1926)

- Acquired (UTC): 2026-12-04T12:47:35Z
- Source: https://api-census.nationalarchives.ie/census/query/census-records.csv; https://c26-api.nationalarchives.ie/api/census/query_c26a/census-records.csv
- Files replaced in the repository: yes
- Source: National Archives of Ireland census, CC BY 4.0. The CSVs are saved as supplied by NAI.
- This report is an audit aid. It does not modify any data.

- New acquisitions: 6. Refreshes of held files: 0.

## Summary

| Year | DED | Logainm ID | Previous records | New records | Added | Removed | Changed | of which serialisation only | Unchanged | Bytes identical | Status | Acquisition |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1901 | Haugh | 1372490 | 0 | 448 | 448 | 0 | 0 | 0 | 0 | n/a | passed | new |
| 1901 | Lough Eask | 1372513 | 0 | 394 | 394 | 0 | 0 | 0 | 0 | n/a | passed | new |
| 1911 | Haugh | 1372490 | 0 | 426 | 426 | 0 | 0 | 0 | 0 | n/a | passed | new |
| 1911 | Lough Eask | 1372513 | 0 | 434 | 434 | 0 | 0 | 0 | 0 | n/a | passed | new |
| 1926 | Haugh | 1372490 | 0 | 375 | 375 | 0 | 0 | 0 | 0 | n/a | passed | new |
| 1926 | Lough Eask | 1372513 | 0 | 305 | 305 | 0 | 0 | 0 | 0 | n/a | passed | new |

Rows are matched on the record ID (`a_id` for 1926, `id` for 1901 and 1911) and compared on the columns both files have. The previous snapshots were written through pandas, which wrote the text `nan` for blanks and wrote whole numbers as floats (`70.0`). NAI's own file has neither. A difference that is only that is labelled serialisation only. Every other difference is labelled substantive and is a difference between the two NAI releases (or, for a column GRA changed, between GRA's version and NAI's), which is what to review.

## Haugh 1901

DEDs in the file: Haugh (448)
NAI's response also held 426 rows of the other census year, which are not in this file.

New acquisition: 448 records, no earlier file to compare with.

## Lough Eask 1901

DEDs in the file: Lougheske (394)
NAI's response also held 0 rows of the other census year, which are not in this file.

New acquisition: 394 records, no earlier file to compare with.

## Haugh 1911

DEDs in the file: Haugh (426)
NAI's response also held 448 rows of the other census year, which are not in this file.

New acquisition: 426 records, no earlier file to compare with.

## Lough Eask 1911

DEDs in the file: Lough Eask (434)
NAI's response also held 0 rows of the other census year, which are not in this file.

New acquisition: 434 records, no earlier file to compare with.

## Haugh 1926

DEDs in the file: Haugh (375)

New acquisition: 375 records, no earlier file to compare with.

## Lough Eask 1926

DEDs in the file: Lougheaks (305)

New acquisition: 305 records, no earlier file to compare with.

