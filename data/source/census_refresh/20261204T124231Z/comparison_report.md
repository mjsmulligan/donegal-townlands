# Census refresh 20261204T124231Z (1901, 1911, 1926)

- Acquired (UTC): 2026-12-04T12:42:31Z
- Source: https://api-census.nationalarchives.ie/census/query/census-records.csv; https://c26-api.nationalarchives.ie/api/census/query_c26a/census-records.csv
- Files replaced in the repository: yes
- Source: National Archives of Ireland census, CC BY 4.0. The CSVs are saved as supplied by NAI.
- This report is an audit aid. It does not modify any data.

- New acquisitions: 0. Refreshes of held files: 15.

## Summary

| Year | DED | Logainm ID | Previous records | New records | Added | Removed | Changed | of which serialisation only | Unchanged | Bytes identical | Status | Acquisition |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1901 | Clogher | 1372439 | 4114 | 4114 | 0 | 0 | 0 | 0 | 4114 | yes | passed | refresh |
| 1901 | Donegal | 1372456 | 2785 | 2785 | 0 | 0 | 0 | 0 | 2785 | yes | passed | refresh |
| 1901 | Laghy | 1372507 | 1343 | 1343 | 0 | 0 | 0 | 0 | 1343 | yes | passed | refresh |
| 1901 | Tawnawully | 1372542 | 709 | 709 | 0 | 0 | 0 | 0 | 709 | yes | passed | refresh |
| 1901 | Tullynaught | 111482 | 1193 | 1193 | 0 | 0 | 0 | 0 | 1193 | yes | passed | refresh |
| 1911 | Clogher | 1372439 | 4080 | 4080 | 0 | 0 | 0 | 0 | 4080 | yes | passed | refresh |
| 1911 | Donegal | 1372456 | 2641 | 2641 | 0 | 0 | 0 | 0 | 2641 | yes | passed | refresh |
| 1911 | Laghy | 1372507 | 1225 | 1225 | 0 | 0 | 0 | 0 | 1225 | yes | passed | refresh |
| 1911 | Tawnawully | 1372542 | 670 | 670 | 0 | 0 | 0 | 0 | 670 | yes | passed | refresh |
| 1911 | Tullynaught | 111482 | 1080 | 1080 | 0 | 0 | 0 | 0 | 1080 | yes | passed | refresh |
| 1926 | Clogher | 1372439 | 3622 | 3622 | 0 | 0 | 2611 | 0 | 1011 | no | passed | refresh |
| 1926 | Donegal | 1372456 | 2366 | 2366 | 0 | 0 | 8 | 0 | 2358 | no | passed | refresh |
| 1926 | Laghy | 1372507 | 994 | 994 | 0 | 0 | 1 | 0 | 993 | no | passed | refresh |
| 1926 | Tawnawully | 1372542 | 512 | 512 | 0 | 0 | 444 | 0 | 68 | no | passed | refresh |
| 1926 | Tullynaught | 111482 | 901 | 901 | 0 | 0 | 761 | 0 | 140 | no | passed | refresh |

Rows are matched on the record ID (`a_id` for 1926, `id` for 1901 and 1911) and compared on the columns both files have. The previous snapshots were written through pandas, which wrote the text `nan` for blanks and wrote whole numbers as floats (`70.0`). NAI's own file has neither. A difference that is only that is labelled serialisation only. Every other difference is labelled substantive and is a difference between the two NAI releases (or, for a column GRA changed, between GRA's version and NAI's), which is what to review.

## Clogher 1901

DEDs in the file: Clogher (948), Magheraclogher (3166)
NAI's response also held 4080 rows of the other census year, which are not in this file.

No row differs from the previous snapshot.

## Donegal 1901

DEDs in the file: Donegal (2785)
NAI's response also held 2641 rows of the other census year, which are not in this file.

No row differs from the previous snapshot.

## Laghy 1901

DEDs in the file: Laghy (1343)
NAI's response also held 1225 rows of the other census year, which are not in this file.

No row differs from the previous snapshot.

## Tawnawully 1901

DEDs in the file: Tawnawully (709)
NAI's response also held 670 rows of the other census year, which are not in this file.

No row differs from the previous snapshot.

## Tullynaught 1901

DEDs in the file: Tullynaught (1193)
NAI's response also held 1080 rows of the other census year, which are not in this file.

No row differs from the previous snapshot.

## Clogher 1911

DEDs in the file: Clogher (829), Magheraclogher (3251)
NAI's response also held 4114 rows of the other census year, which are not in this file.

No row differs from the previous snapshot.

## Donegal 1911

DEDs in the file: Donegal (2641)
NAI's response also held 2785 rows of the other census year, which are not in this file.

No row differs from the previous snapshot.

## Laghy 1911

DEDs in the file: Laghy (1225)
NAI's response also held 1343 rows of the other census year, which are not in this file.

No row differs from the previous snapshot.

## Tawnawully 1911

DEDs in the file: Tawnawully (670)
NAI's response also held 709 rows of the other census year, which are not in this file.

No row differs from the previous snapshot.

## Tullynaught 1911

DEDs in the file: Tullynaught (1080)
NAI's response also held 1193 rows of the other census year, which are not in this file.

No row differs from the previous snapshot.

## Clogher 1926

DEDs in the file: Clogher (665), Magheraclogher (2957)

Added 0, removed 0, changed 2611 (0 serialisation only). First substantive changes (full list in changes.csv in the workflow artifact, column kind):

- id 2645138 Teague McFadden (Ardnagappery): updated_relationship_to_head was 'Son', now 'Head'
- id 2645138 Teague McFadden (Ardnagappery): updated_marriage was '', now 'Married'
- id 2645139 Katherine McFadden (Ardnagappery): updated_relationship_to_head was 'Head', now 'Wife'
- id 2645139 Katherine McFadden (Ardnagappery): updated_religion was '', now 'Roman Catholic'
- id 2645140 Mary Margaret McFadden (Ardnagappery): updated_relationship_to_head was 'Head', now 'Daughter'
- id 2645140 Mary Margaret McFadden (Ardnagappery): updated_religion was '', now 'Roman Catholic'
- id 2645141 Bella McFadden (Ardnagappery): updated_religion was '', now 'Roman Catholic'
- id 2645142 Bridget Gallagher (Ardnagappery): updated_relationship_to_head was 'Son', now 'Servant'
- id 2645142 Bridget Gallagher (Ardnagappery): updated_religion was '', now 'Roman Catholic'
- id 2645143 Peggie Doogan (Ardnagappery): updated_marriage was '', now 'Widow'
- id 2645144 Anthony Doogan (Ardnagappery): updated_relationship_to_head was 'Head', now 'Son'
- id 2645144 Anthony Doogan (Ardnagappery): updated_marriage was 'Widow', now 'Widower'
- id 2645146 Kate Duffy (Ardnagappery): updated_relationship_to_head was 'Head', now 'Daughter'
- id 2645146 Kate Duffy (Ardnagappery): updated_marriage was '', now 'Married'
- id 2645147 James Boyle (Ardnagappery): updated_relationship_to_head was 'Daughter', now 'Grandson'
- id 2645148 John Gallagher (Ardnagappery): updated_relationship_to_head was 'Son', now 'Grandson'
- id 2645149 John Duffy (Ardnagappery): updated_relationship_to_head was 'Son', now 'Head'
- id 2645150 Maggie Duffy (Ardnagappery): updated_relationship_to_head was 'Head', now 'Wife'
- id 2645151 Maggie Duffy (Ardnagappery): updated_relationship_to_head was 'Wife', now 'Daughter'
- id 2645153 Charles Duffy (Ardnagappery): updated_relationship_to_head was 'Daughter', now 'Son'

## Donegal 1926

DEDs in the file: Donegal (2366)

Added 0, removed 0, changed 8 (0 serialisation only). First substantive changes (full list in changes.csv in the workflow artifact, column kind):

- id 2946024 Michael Joseph Cullen (Bridge Street): updated_relationship_to_head was 'Guard', now 'Garda'
- id 2946025 John J Logue (Bridge Street): updated_relationship_to_head was 'Guard', now 'Garda'
- id 2946026 James Cloney (Bridge Street): updated_relationship_to_head was 'Guard', now 'Garda'
- id 2946027 Peter M Breen (Bridge Street): updated_relationship_to_head was 'Guard', now 'Garda'
- id 2946028 Timothy Roddy (Bridge Street): updated_relationship_to_head was 'Guard', now 'Garda'
- id 2946029 Michael Walsh (Bridge Street): updated_relationship_to_head was 'Guard', now 'Garda'
- id 2946030 Denis Bugler (Bridge Street): updated_relationship_to_head was 'Guard', now 'Garda'
- id 2946031 Richard Lennon (Bridge Street): updated_relationship_to_head was 'Guard', now 'Garda'

## Laghy 1926

DEDs in the file: Laghy (994)

Added 0, removed 0, changed 1 (0 serialisation only). First substantive changes (full list in changes.csv in the workflow artifact, column kind):

- id 2615681 Dennis McDaid (Trummon West Bar): relationship_to_head was 'Wife Relative', now 'WifeRelative'

## Tawnawully 1926

DEDs in the file: Tawnawully (512)

Added 0, removed 0, changed 444 (0 serialisation only). First substantive changes (full list in changes.csv in the workflow artifact, column kind):

- id 2748465 Bernard Martin (Ardatowel): relationship_to_head was 'Wife', now 'Head'
- id 2748465 Bernard Martin (Ardatowel): updated_relationship_to_head was 'Wife', now 'Head'
- id 2748466 Ann Martin (Ardatowel): relationship_to_head was 'Sister', now 'Wife'
- id 2748466 Ann Martin (Ardatowel): updated_relationship_to_head was 'Sister', now 'Wife'
- id 2748467 Bridget Martin (Ardatowel): relationship_to_head was 'Head', now 'Daughter'
- id 2748467 Bridget Martin (Ardatowel): updated_relationship_to_head was 'Head', now 'Daughter'
- id 2748468 John Martin (Ardatowel): relationship_to_head was 'Wife', now 'Son'
- id 2748468 John Martin (Ardatowel): updated_relationship_to_head was 'Wife', now 'Son'
- id 2748470 James Martin (Ardatowel): relationship_to_head was 'Daughter', now 'Son'
- id 2748470 James Martin (Ardatowel): updated_relationship_to_head was 'Daughter', now 'Son'
- id 2748471 Peter Cassidy (Ardatowel): relationship_to_head was 'Daughter', now 'Head'
- id 2748471 Peter Cassidy (Ardatowel): updated_relationship_to_head was 'Daughter', now 'Head'
- id 2748472 Ellen Cassidy (Ardatowel): relationship_to_head was 'Grandson', now 'Wife'
- id 2748472 Ellen Cassidy (Ardatowel): updated_relationship_to_head was 'Grandson', now 'Wife'
- id 2748473 John Cassidy (Ardatowel): relationship_to_head was 'Head', now 'Son'
- id 2748473 John Cassidy (Ardatowel): updated_relationship_to_head was 'Head', now 'Son'
- id 2748474 Mary Anne Cassidy (Ardatowel): relationship_to_head was 'Niece', now 'Daughter'
- id 2748474 Mary Anne Cassidy (Ardatowel): updated_relationship_to_head was 'Niece', now 'Daughter'
- id 2748475 Sarah Cassidy (Ardatowel): relationship_to_head was 'Niece', now 'Daughter'
- id 2748475 Sarah Cassidy (Ardatowel): updated_relationship_to_head was 'Niece', now 'Daughter'

## Tullynaught 1926

DEDs in the file: Tullynaught (901)

Added 0, removed 0, changed 761 (0 serialisation only). First substantive changes (full list in changes.csv in the workflow artifact, column kind):

- id 2772510 William Gillespie (Aghlem): relationship_to_head was 'Wife', now 'Head'
- id 2772510 William Gillespie (Aghlem): updated_relationship_to_head was 'Wife', now 'Head'
- id 2772511 John Gillespie (Aghlem): relationship_to_head was 'Daughter', now 'Brother'
- id 2772511 John Gillespie (Aghlem): updated_relationship_to_head was 'Daughter', now 'Brother'
- id 2772512 Catherine Gillespie (Aghlem): relationship_to_head was 'Son', now 'Sister'
- id 2772512 Catherine Gillespie (Aghlem): updated_relationship_to_head was 'Son', now 'Sister'
- id 2772513 Edward Gillespie (Aghlem): relationship_to_head was 'Daughter', now 'Head'
- id 2772513 Edward Gillespie (Aghlem): updated_relationship_to_head was 'Daughter', now 'Head'
- id 2772514 Margaret Gillespie (Aghlem): relationship_to_head was 'Daughter', now 'Wife'
- id 2772514 Margaret Gillespie (Aghlem): updated_relationship_to_head was 'Daughter', now 'Wife'
- id 2772515 Francey Gillespie (Aghlem): relationship_to_head was 'Head', now 'Son'
- id 2772515 Francey Gillespie (Aghlem): updated_relationship_to_head was 'Head', now 'Son'
- id 2772516 Agnes Gillespie (Aghlem): relationship_to_head was 'Wife', now 'Daughter'
- id 2772516 Agnes Gillespie (Aghlem): updated_relationship_to_head was 'Wife', now 'Daughter'
- id 2772517 Annie Gillespie (Aghlem): relationship_to_head was 'Servant', now 'Daughter'
- id 2772517 Annie Gillespie (Aghlem): updated_relationship_to_head was 'Servant', now 'Daughter'
- id 2772518 Lizzie Gillespie (Aghlem): relationship_to_head was 'Head', now 'Daughter'
- id 2772518 Lizzie Gillespie (Aghlem): updated_relationship_to_head was 'Head', now 'Daughter'
- id 2772519 Josephine Gillespie (Aghlem): relationship_to_head was 'Wife', now 'Daughter'
- id 2772519 Josephine Gillespie (Aghlem): updated_relationship_to_head was 'Wife', now 'Daughter'

