"""Checks run before every commit: python tools/validate.py
1. No em dashes in project text and code files.
2. Living-people rule (100/75/50) for townland event records.
3. Census files stay at 1926 or earlier.
4. Preserved census source files match data/source/manifest.csv.
5. Surname variant reference: data/reference/surname_variants.csv (DECISIONS.md, 2026-11-05).
6. Media: townlands/<name>/media/media.csv rows against the library docs/media/, and the source collections in docs/media/sources/ (docs/MEDIA_SPEC.md). Warnings
   are printed but do not fail. No 100/75/50 test is applied to media (DECISIONS.md, 2026-11-03).
7. Stories: every committed townlands/<name>/records/story.json is checked for schema, unique
   ids, evidence ids, dashes, hedge words and numbers (docs/TOWNLAND_STORY_SPEC.md).
8. Civil records: data/source/civil_records (tools/civil_records.py, WP24), and the derived
   data/processed/civil_records files against a fresh build (tools/civil_observations.py).
9. Place aliases, and committed data with no tool of its own: Ballintra labels, civil file format and beat panels,
   DED and townland outlines, the place table, register aliases and the normalised register files (tools/data_checks.py).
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
import attach_census
import census_ded_names
import build_story
import civil_records
import civil_observations
import attach_urban
import place_match
import data_checks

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

# A census file holds one DED only. NAI's search also returns other DEDs whose names contain the query
# (Magheraclogher for Clogher); their rows are never kept.
for ded, files in attach_census.discover_deds().items():
    for year, path in files.items():
        with open(path, encoding='utf-8-sig', newline='') as handle:
            foreign = census_ded_names.foreign_deds(ded, year, (r.get('ded', '') for r in csv.DictReader(handle)))
        if foreign:
            bad.append(f'census file {path.name} holds rows of another DED: {foreign}')

# Verify the source manifest and its exact file inventory. This is also called
# by the command-line tool, but importing the function keeps one implementation.
if verify_manifest() != 0:
    bad.append('source manifest verification failed')

bad += variants_reference.check()
bad += given_names_reference.check()
bad += attach_urban.check_reference()
bad += build_story.check_repo()

# Civil records (WP24): unique keys, known provenance and batch, columns as in tools/civil_records.py, 100/75/50.
bad += civil_records.check_repo()
# Every image-read civil entry has its own image in the media library, unless its page is on the backlog of pages read
# before that rule. A page leaves the backlog once its images are added.
with open(ROOT / "data/reference/civil_image_backlog.csv", newline="", encoding="utf-8") as fh:
    backlog = {(r["record_type"], r["image_id"], n) for r in csv.DictReader(fh) for n in r["entries"].split(";")}
for kind in ("birth", "marriage", "death"):
    with open(ROOT / f"data/source/civil_records/{kind}s.csv", newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            image, entry = r["image_id"].strip(), r["entry_no"].strip()
            if not (r["provenance"].startswith("image_") and image):
                continue
            name = f"civil-{kind}-{image}-{entry}.jpg"
            held = (ROOT / "docs/media/sources/civil-registers" / name).is_file()
            listed = (kind, image, entry) in backlog
            if not held and not listed:
                bad.append(f"{r['row_id']}: no entry image {name}; crop it into docs/media/sources/civil-registers/")
            elif held and listed:
                bad.append(f"civil_image_backlog.csv: {name} is now held, remove entry {entry} from the backlog")
# Stage 2: the derived observation files equal a fresh build, and the place and batch reference files are well formed.
bad += civil_observations.check_repo()
bad += civil_observations.check_questions()

# Place aliases, and the committed data checks that have no tool of their own (tools/data_checks.py).
bad += place_match.check()
bad += data_checks.check_all()

media_errors, media_warnings, media_summary = media.check_repo(ROOT)
bad += media_errors

for warning in media_warnings:
    print('warning: ' + warning)
print(media_summary)
print('\n'.join(bad) or 'validate: ok')
sys.exit(1 if bad else 0)
