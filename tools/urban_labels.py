#!/usr/bin/env python3
"""Urban labels in census returns: a read-only dry run (settlement context, see docs/GAZETTEER_SPEC.md).

In a town's census returns the townland column holds a street or an urban description (Main Street, Donegal Town:
Main Street (part of)), not a townland. The townland matcher cannot place those rows, and they should not be forced
onto a townland. This tool reads the census files of one DED and sorts every written label into a class, so the rows
that are urban stay visible and separate from the townlands that are merely not yet held. It changes no census file,
adds no alias and decides nothing: a row is a prompt for the user.

    python tools/urban_labels.py [--ded Donegal] [--out FILE]

Writes data/processed/places/urban_label_review.csv (generated, safe to regenerate) and prints counts per year.

Columns: ded, census_year, written_label, rows, class, parsed_town, parsed_street, matched_logainm_id, matched_name,
match, basis, status. `match` is exact (the written name is the Logainm name, apart from case, accents and spaces) or
variant (it needed a leading "The" dropped or St read as Street, a spelling the user has not agreed).

Classes, tried in this order:

    townland         the label is a held townland's name or an agreed alias (the existing matcher decides)
    townland_ambiguous  the name fits more than one townland
    urban_labelled   the return itself names the town ("Donegal Town: Main Street (part of)"); the town and street
                     are parsed out and the written label is kept as it is
    street_logainm   the label is the name of a Logainm street of a town in this DED (needs the street rows that
                     `python tools/logainm.py fetch --town <id>` adds to places.csv)
    street_pattern   the last word is a generic street word (Street, Lane, Row, Court, Place, Quay, Diamond...). A
                     guess from the wording alone; it is the weakest class and is never matched to a place
    unclassified     anything else, which includes townlands not yet held and spellings not yet reviewed

`matched_logainm_id` is filled only where Logainm or the existing matcher gives a place. status is always
`unreviewed`: a label is attached to a street only after the user has agreed it.
"""
import argparse
import collections
import csv
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import attach_census as ac  # noqa: E402
import place_match  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / 'data' / 'processed' / 'places' / 'urban_label_review.csv'
FIELDS = ['ded', 'census_year', 'written_label', 'rows', 'class', 'parsed_town', 'parsed_street',
          'matched_logainm_id', 'matched_name', 'match', 'basis', 'status']
STREET_WORDS = {'street', 'st', 'lane', 'row', 'court', 'place', 'alley', 'road', 'terrace', 'square', 'quay',
                'end', 'diamond'}
# "Donegal Town: Main Street (part of)"
LABELLED = re.compile(r'^\s*(?P<town>[^:()]+?)\s*:\s*(?P<street>[^()]+?)\s*(?:\((?P<note>[^)]*)\))?\s*$')


def street_key(text):
    """Comparison key for a street name: case, accents and punctuation ignored, a leading "The" dropped and St read
    as Street. For matching only; the written label is never changed."""
    words = ac.normalise_name(re.sub(r'[^\w\s]', ' ', text or '')).split()
    if words and words[0] == 'the' and len(words) > 1:
        words = words[1:]
    return ' '.join('street' if w == 'st' else w for w in words)


def town_key(text):
    """Comparison key for a town as a return writes it: "Donegal Town" is Donegal."""
    words = street_key(text).split()
    if len(words) > 1 and words[-1] == 'town':
        words = words[:-1]
    return ' '.join(words)


def parse_label(label):
    """(town, street) from a label that names its town, else ('', '')."""
    m = LABELLED.match(label or '')
    return (m['town'].strip(), m['street'].strip()) if m else ('', '')


class Context:
    """The places one DED's labels are tested against."""

    def __init__(self, ded, places_all):
        self.ded = ded
        self.ded_ids = ac.register_ded_ids(ded, places_all)
        self.townlands = place_match.townlands(keyer=ac.normalise_name, rows=places_all)
        # As in census attachment, a label is only a townland of this DED if the DED holds that townland.
        self.scope = {r['logainm_id'] for r in places_all
                      if r['place_type'] == 'townland' and r.get('ded_id') in set(self.ded_ids)}
        self.aliases = {ac.normalise_name(r['alias']): r for r in place_match.aliases().values()}
        self.towns = [r for r in places_all if r['place_type'] == 'town' and r.get('ded_id') in set(self.ded_ids)]
        town_ids = {r['logainm_id'] for r in self.towns}
        self.streets = {}  # street key -> [(logainm_id, name_en, town_id)]
        for r in places_all:
            if r['place_type'] == 'street' and r.get('parent_id') in town_ids:
                self.streets.setdefault(street_key(r['name_en']), []).append(
                    (r['logainm_id'], r['name_en'], r['parent_id']))

    def town_for(self, written):
        """The one held town of this DED that a return's town name stands for, else None."""
        hits = [t for t in self.towns if town_key(t['name_en']) == town_key(written)]
        return hits[0] if len(hits) == 1 else None

    def street(self, written, town=None):
        """(logainm_id, name, how) of the one held street the written name stands for, within `town` if given.

        `how` is `exact` when the written name is the street's Logainm name apart from case, accents and spaces
        (the rule census matching uses for townlands), and `variant` when it needed the street key: a leading
        "The" dropped, or St read as Street. A variant is a spelling the user has not agreed."""
        hits = [h for h in self.streets.get(street_key(written), []) if town is None or h[2] == town['logainm_id']]
        if len(hits) != 1:
            return None
        how = 'exact' if ac.normalise_name(written) == ac.normalise_name(hits[0][1]) else 'variant'
        return hits[0][0], hits[0][1], how


Result = collections.namedtuple(
    'Result', 'cls town street street_id street_name match basis town_id',
    defaults=('', '', '', '', '', '', '', ''))


def classify(label, ctx):
    """A Result for one written label: its class, the town and street parsed from it, the Logainm street it stands
    for (`match` is exact or variant), the basis in words, and the Logainm ID of the town it belongs to."""
    town, street = parse_label(label)
    tid, tname, status = place_match.resolve(label, ctx.townlands, ctx.aliases, scope=ctx.scope,
                                             keyer=ac.normalise_name)
    if status in ('exact', 'alias'):
        return Result('townland', street_id=tid, street_name=tname,
                      basis=f'{status} match to a townland held for this DED')
    if status == 'ambiguous':
        return Result('townland_ambiguous', basis='the name fits more than one townland held for this DED')
    if town:
        held_town = ctx.town_for(town)
        found = ctx.street(street, held_town) if held_town else None
        basis = 'the return names the town'
        town_id = held_town['logainm_id'] if held_town else ''
        if found:
            return Result('urban_labelled', town, street, found[0], found[1], found[2],
                          basis + '; street is a Logainm street of that town', town_id)
        if held_town:
            return Result('urban_labelled', town, street, basis=basis + '; no Logainm street of that name in that town',
                          town_id=town_id)
        return Result('urban_labelled', town, street, basis=basis + '; the town is not held in places.csv')
    found = ctx.street(label) if len(ctx.towns) == 1 else None
    if found:
        return Result('street_logainm', '', '', found[0], found[1], found[2],
                      'the one town in this DED has a Logainm street of this name', ctx.towns[0]['logainm_id'])
    if len(ctx.towns) > 1 and street_key(label) in ctx.streets:
        return Result('street_logainm', basis='more than one town in this DED has a street of this name')
    words = street_key(label).split()
    if words and words[-1] in STREET_WORDS:
        return Result('street_pattern', basis='wording only: the last word is a generic street word')
    return Result('unclassified')


def review(ded, places_all):
    """The review rows for one DED, sorted by year, then by descending row count, then label."""
    ctx = Context(ded, places_all)
    files = ac.discover_deds().get(ded, {})
    out = []
    for year in ac.YEARS:
        if year not in files:
            continue
        counts = {}
        for raw in ac.read_csv(files[year]):
            if ac.row_in_ded(raw, ded, ctx.ded_ids, year):
                counts[raw.get('townland', '')] = counts.get(raw.get('townland', ''), 0) + 1
        for label, n in counts.items():
            r = classify(label, ctx)
            out.append({'ded': ded, 'census_year': year, 'written_label': label, 'rows': n, 'class': r.cls,
                        'parsed_town': r.town, 'parsed_street': r.street, 'matched_logainm_id': r.street_id,
                        'matched_name': r.street_name, 'match': r.match, 'basis': r.basis, 'status': 'unreviewed'})
    return sorted(out, key=lambda r: (r['census_year'], -r['rows'], r['written_label']))


def write(rows, path):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='') as h:
        w = csv.DictWriter(h, fieldnames=FIELDS, lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def summary(rows):
    """Lines of text: records per class for each year."""
    lines = []
    for year in sorted({r['census_year'] for r in rows}):
        by = {}
        for r in rows:
            if r['census_year'] == year:
                by[r['class']] = by.get(r['class'], 0) + r['rows']
        total = sum(by.values())
        lines.append(f'{year}: {total} records. ' + ', '.join(f'{k} {v}' for k, v in sorted(by.items())))
    return lines


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--ded', default='Donegal', help='the DED whose census files are read (default Donegal)')
    ap.add_argument('--out', default=str(DEFAULT_OUT))
    args = ap.parse_args()
    places_all = place_match.read_csv(place_match.PLACES)
    rows = review(args.ded, places_all)
    if not rows:
        print(f'No census files found for the {args.ded} DED.', file=sys.stderr)
        return 1
    write(rows, args.out)
    print('\n'.join(summary(rows)))
    print(f'wrote {args.out}: {len(rows)} labels')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
