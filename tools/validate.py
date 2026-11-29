"""Checks run before every commit: python tools/validate.py
1. No em dashes in project text and code files.
2. Living-people rule (100/75/50) for townland event records.
3. Census files stay at 1926 or earlier.
4. Preserved census source files match data/source/manifest.csv.
5. GEDCOM to census decisions file is well formed (data/research/associations/tree_census_links.csv),
   and every townlands/<name>/records/people.json obeys the 100/75/50 rule.
6. Surname variant reference: data/reference/surname_variants.csv (DECISIONS.md, 2026-11-05).
7. Media: townlands/<name>/media/media.csv rows and files (docs/MEDIA_SPEC.md). Warnings
   are printed but do not fail. No 100/75/50 test is applied to media (DECISIONS.md, 2026-11-03).
8. Stories: every committed townlands/<name>/records/story.json is checked for schema, unique
   ids, evidence ids, dashes, hedge words and numbers (docs/TOWNLAND_STORY_ROLLOUT_SPEC.md, RO-04).
9. Civil records: data/source/civil_records (tools/civil_records.py, WP24), and the derived
   data/processed/civil_records files against a fresh build (tools/civil_observations.py).
Exit code 1 on any failure.
"""
import csv
import datetime
import pathlib
import re
import sys

from source_manifest import verify_manifest
import media
import variants_reference
import given_names_reference
import census_links
import tree_census_links
import gedcom_people
import build_story
import civil_records
import civil_observations

ROOT = pathlib.Path(__file__).resolve().parent.parent
THIS = datetime.date.today().year
LIMIT = {'birth': 100, 'baptism': 100, 'marriage': 75, 'death': 50, 'burial': 50}
bad = []

for path in ROOT.rglob('*'):
    if path.is_file() and path.suffix in {'.md', '.py', '.html', '.yaml', '.yml', '.json', '.txt'} and '.git' not in path.parts and path.name != 'validate.py':
        if '\u2014' in path.read_text(encoding='utf-8', errors='ignore'):
            bad.append(f'em dash in {path.relative_to(ROOT)}')

overrides = {}
override_path = ROOT / 'privacy_overrides.csv'
if override_path.exists():
    with override_path.open(encoding='utf-8', newline='') as stream:
        for row in csv.DictReader(stream):
            overrides[row['person']] = row['decision']

for path in ROOT.glob('townlands/*/records/events.csv'):
    with path.open(encoding='utf-8', newline='') as stream:
        rows = list(csv.DictReader(stream))
    deceased = {row['person'] for row in rows if row['event'] in ('death', 'burial')}
    for row in rows:
        if overrides.get(row['person']) == 'allow':
            continue
        year = int(row['year'])
        limit = LIMIT[row['event']]
        if THIS - year < limit:
            bad.append(f"{path.parent.parent.name}: {row['person']} {row['event']} {year} is less than {limit} years old")
        if row['event'] in ('birth', 'baptism') and THIS - year < 100 and row['person'] not in deceased:
            bad.append(f"{path.parent.parent.name}: {row['person']} presumed living")

for path in (ROOT / 'data' / 'source' / 'census').glob('*.csv'):
    match = re.match(r'(\d{4})_', path.name)
    if match and int(match.group(1)) > 1926:
        bad.append(f'census year after 1926: {path.name}')

# Verify the source manifest and its exact file inventory. This is also called
# by the command-line tool, but importing the function keeps one implementation.
if verify_manifest() != 0:
    bad.append('source manifest verification failed')

# GEDCOM to census decisions (WP16): format, reviewer and date. The person-ID guard
# needs the private GEDCOM, so it runs with: python tools/tree_census_links.py check --gedcom FILE
bad += tree_census_links.check_decisions()
bad += variants_reference.check()
bad += given_names_reference.check()
bad += census_links.check_decisions()
# Family tree research on the pages (WP17): 100/75/50 applied again to every people.json.
bad += gedcom_people.check_repo()

bad += build_story.check_repo()

# Civil records (WP24): unique keys, known provenance and batch, columns as in SCHEMA.md, 100/75/50.
bad += civil_records.check_repo()
# Stage 2: the derived observation files equal a fresh build, and the place and batch reference files are well formed.
bad += civil_observations.check_repo()

media_errors, media_warnings, media_summary = media.check_repo(ROOT)
bad += media_errors

for _w in variants_reference.warnings():
    print("warning: " + _w)

for warning in media_warnings:
    print('warning: ' + warning)
print(media_summary)
print('\n'.join(bad) or 'validate: ok')
sys.exit(1 if bad else 0)
