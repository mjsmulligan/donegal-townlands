"""Flag register forenames that are rare or unseen in the local census.

Usage: python3 tools/register_forename_check.py [ROW_ID ...]

With no row ids, every re-read register row (resolution_by claude) is checked.
The count is the number of people in data/source/census whose first name is the
same name, or in the same family in data/reference/given_name_variants.csv.
A low count is a prompt to look at the image again, not a correction: the
register keeps what the priest wrote.
"""
import collections
import csv
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import given_names_reference as given

ROOT = pathlib.Path(__file__).resolve().parent.parent
RARE = 10


def families():
    out = {}
    for row in given.load():
        for name in row['names']:
            out[given.key(name)] = row['family_id']
    return out


def census_counts(fam):
    counts, total = collections.Counter(), 0
    for path in sorted((ROOT / 'data' / 'source' / 'census').glob('*.csv')):
        with open(path, encoding='utf-8-sig', newline='') as h:
            for row in csv.DictReader(h):
                words = (row.get('firstname') or row.get('first_name') or '').split()
                if words:
                    k = given.key(words[0])
                    counts[fam.get(k, k)] += 1
                    total += 1
    return counts, total


def forenames(row):
    """(role, first name) pairs from a normalised baptism row. The normalised
    file already expands abbreviations such as Margt. and Patt."""
    out = []
    for role, col in (('child', 'child_forename'), ('F', 'father_forename'),
                      ('M', 'mother_forename'), ('S', 'sponsor1'), ('S', 'sponsor2')):
        words = (row.get(col) or '').split()
        if words and (not col.startswith('sponsor') or len(words) > 1):
            out.append((role, words[0]))
    return out


def main(ids):
    fam = families()
    counts, total = census_counts(fam)
    base = ROOT / 'data/source/nli_parish/tawnawilly'
    with open(base / 'raw/tawnawilly_baptisms_raw.csv', encoding='utf-8-sig', newline='') as h:
        reread = {r['row_id'] for r in csv.DictReader(h) if r['resolution_by'] == 'claude'}
    print('census first names counted: %d' % total)
    with open(base / 'normalised/tawnawilly_baptisms_normalised.csv',
              encoding='utf-8-sig', newline='') as h:
        for row in csv.DictReader(h):
            if row['row_id'] not in (ids or reread):
                continue
            for role, name in forenames(row):
                k = given.key(name)
                n = counts[fam.get(k, k)]
                if n < RARE:
                    print('%s\t%s\t%s\t%d' % (row['row_id'], role, name, n))


if __name__ == '__main__':
    main(sys.argv[1:])
