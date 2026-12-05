"""Civil parish and Catholic parish layers for the map index.

Civil parish membership comes from the place table. On the user's Catholic
parish map (2026-12-05), compared by eye, Tawnawilly, Drumhome and Killymard broadly follow the civil parishes
of Donegal, Drumhome and Killymard, a match the user accepted, so each townland is
placed that way. Tawnawilly baptism entries are shown
as evidence on the townland card and do not move a townland. These are not surveyed parish boundaries."""
import collections, csv, json, pathlib
try:
    from tools.build_ded_boundaries import dissolve, polygons_of, ring_area
except ImportError:
    from build_ded_boundaries import dissolve, polygons_of, ring_area
CATHOLIC_OF = {'Donegal': 'Tawnawilly', 'Drumhome': 'Drumhome', 'Killymard': 'Killymard'}
ROOT = pathlib.Path(__file__).resolve().parent.parent
PLACES = ROOT / 'data' / 'processed' / 'places'
BAPTISMS = ROOT / 'data' / 'source' / 'nli_parish' / 'tawnawilly' / 'normalised' / 'tawnawilly_baptisms_normalised.csv'


def rows(path):
    if not path.is_file():
        return []
    with path.open(encoding='utf-8-sig', newline='') as h:
        return list(csv.DictReader(h))


def shape(slugs, outlines):
    """(geometry, label point as [lat, lng]) for the merged outlines of these townlands."""
    polys = [p for s in slugs if s in outlines for p in polygons_of(outlines[s])]
    if not polys:
        return None, None
    merged = dissolve(polys)
    ring = max((p[0] for p in merged), key=lambda r: abs(ring_area(r)))
    area, x, y = ring_area(ring), 0.0, 0.0
    for a, b in zip(ring, ring[1:]):
        k = a[0] * b[1] - b[0] * a[1]
        x += (a[0] + b[0]) * k
        y += (a[1] + b[1]) * k
    return {'type': 'MultiPolygon', 'coordinates': merged}, [y / (6 * area), x / (6 * area)]


def load(entries):
    """{'townlands': {slug: {...}}, 'civil': [features], 'catholic': [features]} for the cases in entries."""
    places = rows(PLACES / 'places.csv')
    by_id = {p['logainm_id']: p for p in places}
    slug_of = {r['logainm_id']: r['case_path'].split('/')[-1] for r in rows(PLACES / 'townland_cases.csv')}
    ref = {r['civil_parish_id']: r for r in rows(ROOT / 'data' / 'reference' / 'civil_parishes.csv')}
    read = collections.Counter(r['townland'] for r in rows(BAPTISMS) if r['townland_status'] in ('verified', 'dictionary'))
    outlines = {e['slug']: e['outline'] for e in entries if e.get('outline')}
    shown = {e['slug'] for e in entries}
    townlands, civil, catholic = {}, collections.defaultdict(list), collections.defaultdict(list)
    for lid, slug in slug_of.items():
        p = by_id.get(lid)
        if not p or slug not in shown:
            continue
        parish = ref.get(p['civil_parish_id'])
        ded = by_id.get(p['ded_id'])
        evidence = read[p['name_en']]
        civil_name = parish['name_en'] if parish else ''
        church = CATHOLIC_OF.get(civil_name, '')
        townlands[slug] = {'civil': civil_name, 'ded': ded['name_en'] if ded else '',
                           'catholic': church, 'baptisms': evidence}
        if parish:
            civil[p['civil_parish_id']].append(slug)
        if church:
            catholic[church].append(slug)

    def feature(name, slugs, count):
        geometry, label = shape(sorted(slugs), outlines)
        return {'type': 'Feature', 'properties': {'name': name, 'count': count, 'label': label},
                'geometry': geometry} if geometry else None
    out = [feature(ref[i]['name_en'], s, '%d of %s townlands' % (len(s), ref[i]['townlands_listed']))
           for i, s in sorted(civil.items())]
    church = []
    for name in sorted(catholic):
        f = feature(name, catholic[name], '%d townlands' % len(catholic[name]))
        if f:
            f['properties']['colour'] = {'Tawnawilly': '#EBC94B', 'Drumhome': '#8FD3C8', 'Killymard': '#E8A6B8'}[name]
            church.append(f)
    return {'townlands': townlands, 'civil': [f for f in out if f], 'catholic': church}
