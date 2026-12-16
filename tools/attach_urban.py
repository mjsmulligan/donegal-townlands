#!/usr/bin/env python3
"""Attach a town's census rows to its settlement record (docs/GAZETTEER_SPEC.md, Towns and streets).

In a town's census returns the townland column holds a street, not a townland, so census attachment places those
rows nowhere. This writes them to a settlement record beside the townland cases:

    settlements/<slug>/place.json                 the Logainm town, as place.json is for a townland
    settlements/<slug>/records/census.json        rows by year, as for a townland, plus st and sid (below)
    settlements/<slug>/records/census_match.json  how each written label was placed, and what was left out

    python tools/attach_urban.py --town 1414072 [--ded Donegal] [--slug donegal-town]

Each row is the same row a townland case holds (tools/attach_census.build_row) with two more keys: `st`, the label
as written in the census, never changed, and `sid`, the Logainm ID of its street or blank.

A label is attached only on a basis that needs no spelling agreed with the user, in this order:

    reference           a row in data/reference/urban_labels.csv, which holds what the user has agreed
    return_names_town   the return itself names the town ("Donegal Town: Main Street (part of)"). The street is set
                        only if its written name is the Logainm name; otherwise sid is blank and the label is
                        listed as unattached to a street for the user to agree
    exact_street_name   the written label is the Logainm name of a street of this town, apart from case, accents
                        and spaces, and the DED holds one town. Not used when the name is also a townland of the
                        project (The Glebe is a street and the Glebe townland): that is held back for the user

Everything else stays out and is listed in census_match.json with its row count: a variant spelling (Diamond for The
Diamond, Tyrconnell Street for Tirchonaill Street), a label Logainm has no street for (Bridge End, Water Lane) and
anything unrecognised. Nothing is guessed and no census file is changed.

A settlement folder whose census_match.json was not written by this tool is never overwritten.
"""
import argparse
import csv
import difflib
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import attach_census as ac  # noqa: E402
import place_match  # noqa: E402
import urban_labels as ul  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
SETTLEMENTS = ROOT / 'settlements'
REFERENCE = ROOT / 'data' / 'reference' / 'urban_labels.csv'
FIELDS = ['label', 'census_year', 'town_logainm_id', 'street_logainm_id', 'authority', 'basis', 'added', 'notes']
MARKER = 'donegal-townlands.attach_urban'


def read_reference(path=REFERENCE):
    """{(label key, year or ''): row} for every agreed label."""
    out = {}
    for r in place_match.read_csv(path):
        out[(ac.normalise_name(r['label']), (r.get('census_year') or '').strip())] = r
    return out


def check_reference(path=REFERENCE, places=place_match.PLACES):
    """Problems with the reference file, as a list of messages. Empty means fine."""
    path = pathlib.Path(path)
    if not path.is_file():
        return []
    with path.open(encoding='utf-8-sig', newline='') as h:
        header = next(csv.reader(h), [])
    if header != FIELDS:
        return [f'urban_labels.csv header is {header}, expected {FIELDS}']
    rows = place_match.read_csv(places)
    kinds = {r['logainm_id']: r for r in rows}
    errors, seen = [], set()
    for i, r in enumerate(place_match.read_csv(path), 2):
        where = f'urban_labels.csv line {i} ({r.get("label")})'
        k = (ac.normalise_name(r['label']), (r.get('census_year') or '').strip())
        if not k[0]:
            errors.append(where + ': needs a label')
        if k in seen:
            errors.append(where + ': label repeats for that year')
        seen.add(k)
        if k[1] and k[1] not in {str(y) for y in ac.YEARS}:
            errors.append(where + f': census_year {k[1]} is not a census year held')
        town = kinds.get(r['town_logainm_id'])
        if not town or town['place_type'] != 'town':
            errors.append(where + f': town_logainm_id {r["town_logainm_id"]} is not a town in places.csv')
        sid = (r.get('street_logainm_id') or '').strip()
        if sid:
            street = kinds.get(sid)
            if not street or street['place_type'] != 'street':
                errors.append(where + f': street_logainm_id {sid} is not a street in places.csv')
            elif town and street.get('parent_id') != r['town_logainm_id']:
                errors.append(where + f': street {sid} is not a street of town {r["town_logainm_id"]}')
        for field in ('authority', 'basis'):
            if not (r.get(field) or '').strip():
                errors.append(where + ': needs ' + field)
    return errors


def decide(label, year, result, town_id, reference):
    """(method, street_id) when the label attaches to this town, else (None, '')."""
    ref = reference.get((ac.normalise_name(label), str(year))) or reference.get((ac.normalise_name(label), ''))
    if ref:
        if ref['town_logainm_id'] != town_id:
            return None, ''
        return 'reference', (ref.get('street_logainm_id') or '').strip()
    if result.town_id != town_id:
        return None, ''
    if result.cls == 'urban_labelled':
        return 'return_names_town', result.street_id if result.match == 'exact' else ''
    if result.cls == 'street_logainm' and result.match == 'exact' and result.street_id:
        return 'exact_street_name', result.street_id
    return None, ''


def plan(ded, town_id, places_all, reference):
    """What attaches to the town: ({year: [row]}, {year: [spelling record]}, {year: [left-out record]})."""
    ctx = ul.Context(ded, places_all)
    townland_keys = {ul.street_key(r['name_en']) for r in places_all if r['place_type'] == 'townland'}
    names = {r['logainm_id']: r['name_en'] for r in places_all if r['place_type'] == 'street'
             and r.get('parent_id') == town_id}
    files = ac.discover_deds().get(ded, {})
    rows, spellings, left = {}, {}, {}
    for year in ac.YEARS:
        if year not in files:
            continue
        by_label = {}
        for raw in ac.read_csv(files[year]):
            if ac.row_in_ded(raw, ded, ctx.ded_ids, year):
                by_label.setdefault(raw.get('townland', ''), []).append(raw)
        for label, raws in sorted(by_label.items()):
            result = ul.classify(label, ctx)
            method, sid = decide(label, year, result, town_id, reference)
            note = ''
            if method == 'exact_street_name' and ul.street_key(result.street_name) in townland_keys:
                method, sid, note = None, '', 'the name is also a townland of the project: a street or the townland'
            if method is None:
                if result.cls != 'townland':
                    similar = [result.street_name] if result.match == 'variant' else difflib.get_close_matches(
                        label, sorted(set(names.values())), n=2, cutoff=0.8)
                    left.setdefault(str(year), []).append({'spelling': label, 'rows': len(raws), 'class': result.cls,
                                                           'similar_streets_not_confirmed': '; '.join(similar),
                                                           'note': note})
                continue
            spellings.setdefault(str(year), []).append({'spelling': label, 'method': method, 'rows': len(raws),
                                                        'street_id': sid, 'street_name': names.get(sid, '')})
            for raw in raws:
                rows.setdefault(str(year), []).append(dict(ac.build_row(year, raw), st=label, sid=sid))
    if '1926' in rows:
        rows['1926'].sort(key=lambda z: z['fo'])
    return rows, spellings, left


def slug_for(town):
    return re.sub(r'[^a-z0-9]+', '-', town['name_en'].casefold()).strip('-') + '-town'


def write_json(path, data, compact=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='') as h:
        json.dump(data, h, ensure_ascii=False, separators=(',', ':') if compact else None,
                  indent=None if compact else 1)
        h.write('\n')


def attach(ded, town_id, slug=None, places_path=place_match.PLACES, reference_path=REFERENCE, out=None):
    """Write the settlement record. Returns (message lines, ok)."""
    places_all = place_match.read_csv(places_path)
    town = next((r for r in places_all if r['logainm_id'] == str(town_id) and r['place_type'] == 'town'), None)
    if not town:
        return [f'ERROR: {town_id} is not a town in places.csv. Run the Logainm snapshot with town_ids first.'], False
    problems = check_reference(reference_path, places_path)
    if problems:
        return ['ERROR: ' + p for p in problems], False
    reference = read_reference(reference_path)
    rows, spellings, left = plan(ded, str(town_id), places_all, reference)
    if not rows:
        return [f'ERROR: no census rows of the {ded} DED attach to {town["name_en"]} ({town_id}).'], False

    base = pathlib.Path(out or SETTLEMENTS) / (slug or slug_for(town))
    census_path, match_path = base / 'records' / 'census.json', base / 'records' / 'census_match.json'
    if match_path.is_file():
        if json.loads(match_path.read_text(encoding='utf-8')).get('_generated_by') != MARKER:
            return [f'ERROR: {match_path} was not written by this tool. Left untouched.'], False
    elif census_path.is_file():
        return [f'ERROR: {census_path} exists and was not written by this tool. Left untouched.'], False

    methods = {s['method'] for y in spellings.values() for s in y}
    write_json(base / 'place.json', dict({k: v for k, v in town.items() if k != 'parent_id'}, _generated_by=MARKER))
    write_json(census_path, rows, compact=True)
    write_json(match_path, {
        '_generated_by': MARKER,
        'status': 'proposed' if methods & {'return_names_town', 'exact_street_name'} else 'reviewed',
        'note': ('Labels placed by the return naming the town, or by an exact Logainm street name, are proposed and '
                 'not yet reviewed. Labels in data/reference/urban_labels.csv were agreed by the user. The rest are '
                 'listed under unattached and are not in census.json.'),
        'town': str(town_id),
        'ded': ded,
        'years': {y: {'spellings': spellings[y], 'people': len(rows[y])} for y in sorted(rows)},
        'unattached': {y: sorted(left[y], key=lambda r: -r['rows']) for y in sorted(left)},
    })
    lines = [f'{town["name_en"]} ({town_id}): wrote {base.relative_to(base.parents[1]) if not out else base}']
    for y in sorted(rows):
        by = {}
        for s in spellings[y]:
            by[s['method']] = by.get(s['method'], 0) + s['rows']
        out_rows = sum(r['rows'] for r in left.get(y, []))
        lines.append(f'  {y}: {len(rows[y])} records attached ({", ".join(f"{k} {v}" for k, v in sorted(by.items()))}); '
                     f'{out_rows} urban or unrecognised records left out')
    return lines, True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--town', type=int, required=True, help='Logainm ID of the town (Donegal Town is 1414072)')
    ap.add_argument('--ded', default='Donegal', help='the DED whose census returns are read')
    ap.add_argument('--slug', help='folder name under settlements/ (default: the town name and -town)')
    args = ap.parse_args()
    lines, ok = attach(args.ded, args.town, args.slug)
    print('\n'.join(lines), file=sys.stdout if ok else sys.stderr)
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
