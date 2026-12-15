Census source profile: National Archives of Ireland

Location: "docs/methods/source-profiles/census.md"
Source: National Archives of Ireland (NAI), census returns for 1901, 1911 and 1926
Acquisition: GitHub Actions workflow ".github/workflows/census-refresh.yml"
Acquisition tool: "tools/refresh_census.py"

1. Source and coverage

The project uses the NAI's digitised census transcriptions for 1901, 1911 and 1926.

The NAI supplies structured CSV data rather than page images requiring project transcription. The source files are preserved as supplied. They are not converted to a project-defined schema or edited to incorporate research corrections.

The source is acquired by District Electoral Division (DED). The project identifies DEDs using Logainm IDs, while NAI uses its own DED names. These do not always correspond exactly.

2. Acquisition workflow

The authoritative acquisition procedure is the GitHub Actions workflow:

".github/workflows/census-refresh.yml" - Refresh census from NAI

It is a manual workflow. It requires no API key or repository secret.

Inputs

Input| Behaviour
"years"| Selects 1901 and 1911, 1926, or all three years. Defaults to 1901 and 1911.
"ded_ids"| Optional comma-separated Logainm DED IDs. If empty, all DEDs already held are refreshed.
"apply"| If unticked, runs a dry run and reports results. If ticked, replaces source files and pushes a review branch. Defaults to true.
"allow_schema_change"| Allows column changes beyond the expected absence of "townland_clean" and "ded_clean" in 1901/1911. Defaults to false.

Only the selected years are eligible for change. A guard step checks the resulting changes before a review branch is committed.

Workflow

The workflow:

1. Checks out the repository and sets up Python 3.12.
2. Installs "requests".
3. Runs the refresh-tool tests ("test_refresh_census.py").
4. Resolves the selected years and any schema-change permission.
5. Runs "tools/refresh_census.py" in dry-run or apply mode, staging downloads outside the repository.
6. Collects the refresh report and uploads it as the "census-refresh-report" artifact, retained for 90 days.
7. In apply mode, checks that only permitted source files, manifest entries and refresh records have changed.
8. Runs "tools/validate.py".
9. Creates and pushes a timestamped "census-refresh-<years>-<UTC timestamp>" review branch.

The workflow does not create or merge a pull request. The resulting branch must be reviewed and merged separately.

If acquisition or validation fails, the workflow fails. The refresh tool stages and checks the downloads before replacing files; its replacement process backs up files and restores them if a replacement step fails.

Review

For a refresh that will replace source files, first run with "apply" unticked. Review the comparison report and resolve any unexpected differences before running again with "apply" ticked.

Schema changes should only be permitted after reviewing the dry-run report. The normal absence of "townland_clean" and "ded_clean" from 1901/1911 is expected; these were previously added by GRA, not supplied by NAI.

Review the resulting branch before merging it.

3. Source preservation

The CSV files in "data/source/census/" preserve NAI's supplied data.

- Do not add project metadata or research corrections to the source CSVs.
- Do not normalise names, places or values in the source files.
- Do not change the source column names or order.
- Acquisition metadata belongs in "data/source/manifest.csv", not in the CSV.
- Project corrections and derived interpretations belong in downstream records.

The refresh process records acquisition information and comparison reports under "data/source/census_refresh/".

The 1901 and 1911 acquisition endpoint returns both years together. The refresh tool separates the response by census year while retaining the original row content. The expected absence of the former GRA-added "townland_clean" and "ded_clean" columns is not treated as an NAI schema change.

4. DED identification

The project uses Logainm DED IDs to identify the geographical units to acquire. NAI's DED names are recorded separately in:

"data/reference/census_ded_names.csv"

This handles differences between the register's DED name and NAI's name.

NAI may also hold a single DED where the place register has more than one. In that case, the register DEDs can share the same NAI DED name and source file. The source is acquired once and retained intact; downstream attachment assigns rows to townlands.

The refresh workflow uses the place register to resolve DED names, county and file names. A new DED must therefore be present in the place data before census acquisition.

5. Processing after acquisition

The refresh workflow changes source files and their acquisition records only. It does not regenerate derived census records or rebuild townland stories.

The subsequent processing pipeline is separate:

- "tools/attach_census.py" matches source rows to townlands and produces derived census records and matching information.
- "data/processed/places/census_spelling_review.csv" records census spellings requiring review.
- "records/corrections.json" holds applicable researcher corrections to derived records.
- Story and site builds consume the resulting processed data.

One DED per file. NAI's search matches a DED name as a substring, so the Clogher query also returns the Magheraclogher DED, a district in west Donegal. Its rows are not kept (decision of the user, 2026-12-15). "tools/refresh_census.py" selects the rows of the DED asked for, as it selects the census year, and reports how many it left out. "tools/validate.py" fails if a census file holds another DED's rows. One rule, "census_ded_names.row_belongs", is used by both and by the tools that read the files. A file shared by several register DEDs (Ballintra) keeps the parts NAI divides it into.

The source CSVs remain unchanged by this processing. Matching, normalisation and corrections must remain distinguishable from NAI's original transcription.

See "docs/DATA_ARCHITECTURE.md" for the wider relationship between source, processed and research data.

6. Limits

The census returns are evidence of the information recorded by the enumerator and supplied by NAI. They do not, by themselves, establish that every name, age, relationship, occupation or place spelling is correct.

The three census years have different source schemas. They should not be forced into one uniform source format. Project processing can derive a common representation where useful, while retaining the differences in the original records.

Census identity links across years are a separate, optional research activity. They are not part of acquisition or townland attachment. See "docs/CENSUS_LINKS.md".
