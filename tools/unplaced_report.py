"""One report of everything the sources could not place on a townland, and why.

Read-only. It reads what each source already holds and writes one CSV, so a place that could not be matched is
visible in one place rather than in four review files. It changes no source and decides nothing: a row is a prompt
for the user, and a spelling is added to data/reference/place_aliases.csv only after it has been discussed.

    python tools/unplaced_report.py [--out FILE]      default data/processed/unplaced.csv (not committed)

Columns: source, scope, place_as_written, count, reason, suggestion, example_rows, decide_in.

Sources: the census (spellings in census_spelling_review.csv that are neither matched nor decided), the civil
records (place_review.csv), the Tawnawilly baptisms (a written place with no Logainm ID, and a baptism with no place
recorded) and the Drumhome register (every residence the parish check does not place).
"""
import argparse
import csv
import pathlib
import sys
from collections import OrderedDict

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import place_match  # noqa: E402
import register_places_check as rpc  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / 'data' / 'processed' / 'unplaced.csv'
CENSUS_REVIEW = ROOT / 'data' / 'processed' / 'places' / 'census_spelling_review.csv'
CIVIL_REVIEW = ROOT / 'data' / 'processed' / 'civil_records' / 'place_review.csv'
TAW_BAPTISMS = ROOT / 'data' / 'source' / 'nli_parish' / 'tawnawilly' / 'normalised' / 'tawnawilly_baptisms_normalised.csv'
DRH_RAW = ROOT / 'data' / 'source' / 'nli_parish' / 'drumhome' / 'raw'
FIELDS = ['source', 'scope', 'place_as_written', 'count', 'reason', 'suggestion', 'example_rows', 'decide_in']
EXAMPLES = 5

# Census statuses that are matched or decided. Anything else is unplaced.
CENSUS_PLACED = {'accepted', 'accepted_in_case', 'alias'}
# Drumhome statuses the parish check counts as a placed residence.
DRUMHOME_PLACED = {'in_parish', 'verified_alias', 'external'}
REASONS = {
    'unreviewed': 'a spelling not yet reviewed',
    'ambiguous': 'a spelling that fits more than one townland',
    'unmatched': 'no townland of that name',
    'parish_ambiguous': 'a name that fits more than one townland in the parish',
    'near_parish': 'near the name of a townland in the parish',
    'known_elsewhere': 'a townland outside the parish',
    'near_elsewhere': 'near the name of a townland outside the parish',
    'not_read': 'the residence could not be read',
}


def read(path):
    path = pathlib.Path(path)
    if not path.is_file():
        return []
    with path.open(encoding='utf-8-sig', newline='') as h:
        return list(csv.DictReader(h))


def row(source, scope, place, count, reason, suggestion='', examples=(), decide_in=''):
    examples = list(examples)
    shown = ' '.join(examples[:EXAMPLES]) + (f' (and {len(examples) - EXAMPLES} more)' if len(examples) > EXAMPLES else '')
    return OrderedDict(source=source, scope=scope, place_as_written=place, count=count, reason=reason,
                       suggestion=suggestion, example_rows=shown, decide_in=decide_in)


def census_rows():
    out = []
    for r in read(CENSUS_REVIEW):
        if r['status'] in CENSUS_PLACED:
            continue
        label = REASONS.get(r['status'], r['status'])
        out.append(row(f"census {r['census_year']}", r['ded'] + ' DED', r['census_spelling'], int(r['rows'] or 0), label,
                       r['similar_places_not_confirmed'], decide_in='data/processed/places/census_spelling_review.csv'))
    return out


def civil_rows():
    out = []
    for r in read(CIVIL_REVIEW):
        if r['place_status'] not in ('unmatched', 'ambiguous'):
            continue
        out.append(row('civil records', 'civil registers', r['place_as_written'], int(r['count'] or 0),
                       REASONS[r['place_status']], r['suggestion'], r['rows'].split(),
                       'data/reference/place_aliases.csv'))
    return out


def tawnawilly_rows():
    groups = OrderedDict()
    for r in read(TAW_BAPTISMS):
        if r['logainm_id']:
            continue
        written = r['townland_as_written'].strip()
        if not written:
            key, reason = '', 'the register records no place'
        elif r['townland_status'] == 'ambiguous':
            key, reason = written, REASONS['ambiguous']
        else:
            key, reason = written, 'no townland of that name'
        groups.setdefault((key, reason), []).append(r['row_id'])
    out = []
    for (written, reason), ids in groups.items():
        out.append(row('Tawnawilly baptisms', 'Tawnawilly register', written or '(no place recorded)', len(ids), reason,
                       examples=ids, decide_in='' if not written else 'data/reference/place_aliases.csv'))
    return out


def drumhome_rows():
    ctx = rpc.load()
    out = []
    for kind in ('baptisms', 'marriages'):
        groups = OrderedDict()
        for r in read(DRH_RAW / f'drumhome_{kind}_raw.csv'):
            for _f, value in rpc.fields(kind, r['reading_1']):
                status, cand, _sim = rpc.classify(value, ctx)
                if status in DRUMHOME_PLACED:
                    continue
                groups.setdefault((value, status, cand), []).append(r['row_id'])
        for (value, status, cand), ids in groups.items():
            out.append(row(f'Drumhome {kind}', 'Drumhome register', value, len(ids), REASONS.get(status, status),
                           cand, ids, 'data/reference/place_aliases.csv'))
    return out


def build():
    rows = census_rows() + civil_rows() + tawnawilly_rows() + drumhome_rows()
    rows.sort(key=lambda r: (r['source'], -r['count'], r['place_as_written']))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--out', default=str(DEFAULT_OUT))
    args = ap.parse_args(argv)
    rows = build()
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('w', encoding='utf-8', newline='') as h:
        w = csv.DictWriter(h, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    totals = OrderedDict()
    for r in rows:
        t = totals.setdefault(r['source'], [0, 0])
        t[0] += 1
        t[1] += r['count']
    for source, (places, records) in totals.items():
        print(f'{source}: {places} places, {records} records')
    print(f'wrote {out}')
    return rows


if __name__ == '__main__':
    main()
