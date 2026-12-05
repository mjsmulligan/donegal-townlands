# Source profile: Drumhome (Drumholm) parish register

Repo location: `docs/methods/source-profiles/drumhome-register.md`

Follows the template in `docs/methods/image-only-source-method.md`. Status: draft, started from the NLI parish page before any images have been read. Items marked "to confirm" need checking against the images.

| Question | Answer |
|---|---|
| Source name and holder | Drumholm parish register, Diocese of Raphoe, County Donegal. National Library of Ireland parish registers site: https://registers.nli.ie/parishes/1005 |
| Name forms | NLI heading is Drumholm. NLI lists the variant forms Ballintra and Drumhome. The repo uses Drumhome. Record the form as written on each page, and the Logainm form separately |
| Reference number and image address pattern | Baptisms: microfilm 04599/06. Marriages: microfilm 04599/07. Image address pattern to confirm. Tawnawilly used `https://registers.nli.ie/pages/vtls000631954_0NN`, but this parish will have its own identifier and may differ for each microfilm |
| Date range and pages supplied | Baptisms 17 Jun 1866 to 25 Mar 1881, 74 images. Marriages 12 Aug 1866 to 27 Feb 1881, 34 images. Baptism images, from the NLI multi-page view: images 1 to 3 are front matter (a title page, a small loose slip and a plain cover), records run from image 4 to image 73, and image 74 is the plain back cover. That is 70 record images. The marriage file's structure is still to check |
| Pages missing or not supplied | None apparent in the baptism thumbnails, since the sequence runs unbroken from image 4 to 73. Continuity of the entry numbering still needs checking against the images. Marriage file to check |
| Unit of record | An event: one baptism or one marriage per entry. Two microfilms, so two separate files as for Tawnawilly |
| Page layout and printed columns | Printed Latin form with ruled columns. Each baptism image is a double-page spread. Left page: entry number, baptised forename, surname, birth day, birth month, parents' names (father, then mother), residence. Right page: baptism day, baptism month, baptiser, sponsors (two names, one per line), remarks. The right page has no entry number, so its rows are matched to the left page by row position. The first spread has 16 rows per page. Whether entry numbers restart each year is to confirm |
| Hand and clerk conventions | Forenames are Latinised for children, parents and sponsors (for example Joannes, Jacobus, Patricius, Margarita, Brigida), while surnames are in English spelling. The mother's surname appears to be given on each row. Two baptisers appear on the first spread: Joannes Ward with an abbreviated title, and Joannes Collins as vicarius or curate. Record as written. A struck-through surname occurs at entry 9. Further conventions, and whether the clerk changes between years, to confirm over more pages |
| Date conventions | The year is printed once in the page heading (Anno Domini 1866) and not repeated on each row, so it must be carried from the heading. Each row has two dates: birth on the left page and baptism on the right page. The day is an ordinal (9th, 3rd) and the month is in Latin genitive (Junii, Julii, Augusti). NLI's start date of 17 Jun 1866 matches the baptism date of entry 1 as I read it, so NLI seems to date the volume by baptism. Out-of-sequence entries to confirm |
| What the source can prove | That a baptism or marriage was recorded, with names, townlands, sponsors and witnesses as the clerk wrote them |
| What the source cannot prove | Correct spelling, and legal identity of parties from the register alone |
| Corroborating sources, in order of use | Surname and townland dictionaries (see risks), then internal links (same couple, siblings, repeat sponsors, marriage witnesses who reappear as sponsors), then 1901, 1911 and 1926 census, then civil records captured as their own source, then local knowledge |
| Known risks | The townland dictionary in the project was built for the current area of work and does not cover the whole parish. Decision (Mike, 5 Dec 2026): the wider parish is out of current scope, and townlands or surnames missing from the dictionaries are added as they turn up, each with its source. Damage on the first spread: a torn left edge near entries 5, 6 and 16, plus staining. From the thumbnails, many spreads from roughly image 30 to image 60 look darker or unevenly exposed, often on one side of the spread, so legibility may drop in the middle of the volume. The loose slip at image 2 and the title page at image 1 should be read, since they may carry information about the register. Everything else to confirm from the images |
| Key format | Proposed: source prefix plus type, page and record number, as for Tawnawilly. Prefix to decide (for example DRH or DRM). Example: `DRH-B-p015-r180`. Record numbers may repeat across pages, so page stays in the key |
| Schema differences from the register template | Likely none, but check against the Tawnawilly `SCHEMA.md`. One entry is split across two pages and the right page has no entry number, so the raw string should run the left-page columns first, then the right-page columns, joined by `\|`, with the halves matched by row. There are two dates per row, birth and baptism |
| Position in the source hierarchy | Primary record of the event, with an interpretive spelling layer. Civil and census evidence take precedence where they conflict on dates |
| Repo location | Proposed: raw files under `data/source/nli_parish/drumhome/` with a `SCHEMA.md`, mirroring Tawnawilly |

## Observations from image 4 (first record spread)

These are layout observations from a first look, not a transcription. Readings of names and dates are provisional and are not stage 1 data.

- The year sits in the page heading, so each row needs the year carried forward.
- Entries 2 and 3 appear to share parents, birth date and residence, which suggests twins. To confirm from the full-size image.
- The top margin and the remarks column carry numeric marks (for example 66) that look like later archive or indexing marks rather than clerk entries. Treat them as non-register unless shown otherwise.
- If every spread carried 16 rows, 70 record images would hold roughly 1,100 baptisms. This is a rough guide only, since later spreads may differ.
- Contrast is good on the left page and fades toward the lower right of the right page.
- Image 5 (second spread): entries 17 to 32 continue the numbering from image 4, so the numbering runs continuously through at least the rest of 1866. Whether it restarts each year is still to confirm.
- The clerk prints leaf numbers at the top of each page (3 and 4 on image 5), so the NLI image number differs from the clerk's leaf number. Keep the key on the image number and record the leaf numbers in the comment or a separate column.
- Image quality varies between spreads. On image 5 the left page is clear, but a tear along the binding crosses the residence column, and the right page fades toward the lower right.

## Notes from the NLI page

- Same microfilm series as Tawnawilly (04599), same diocese (Raphoe), and the date ranges overlap, so the clerk conventions and the template may carry over. Do not assume this until the pages are read.
- The baptism register starts about six years earlier than Tawnawilly's, and the marriage register begins in 1866 as well. This extends the span for linking families to the 1901 census and to civil records, which began in 1864.
- NLI notes that more information on the registers may be found at Irish Ancestors and Roots Ireland. Treat those as separate sources with their own stage 1 capture if used.

## First steps

1. Confirm the image address pattern and obtain the page images for both microfilms.
2. Read a sample of pages to fill in layout, clerk conventions and date conventions above.
3. Decide the key prefix and file locations.
4. Add townlands to the dictionary only as they turn up, noting the source of each addition.
5. Then begin stage 1 transcription, baptisms first, as for Tawnawilly.
