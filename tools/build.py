"""Build the map index (docs/index.html) and hold the helpers the story builder shares.
Usage:
    python tools/build.py        rewrite docs/index.html from engine/index.html

The townland pages are the stories written by tools/build_story.py (docs/data/<name>.js, played by docs/story.html?t=<name>). This script
only lists them: one card per case, tagged Records Held or Townland Record by the
case's state, and a link to its story where one exists. A case with too few records for a story gets a
card and no link. The walk and the timeline pages were removed on 2026-11-26 (DECISIONS.md).

States, used for the index: ready (authored study with census), partial (some evidence)
and empty (place record only).

Building never deletes a page and never changes a case folder. docs/index.html is never edited by
hand (its layout is engine/index.html). To rebuild everything: python tools/build_story.py --all, then this."""
import collections, csv, datetime, html as htmllib, json, re, shutil, sys, pathlib
try:
    from tools import media, variants_reference
except ImportError:                  # run as a script: python tools/build.py
    import media, variants_reference
try:
    from tools import parishes as parish_layers
except ImportError:
    import parishes as parish_layers
ROOT = pathlib.Path(__file__).resolve().parent.parent
NEEDED = ('townland.json', 'content.json', 'records/census.json')
EVIDENCE = NEEDED + ('records/events.csv', 'records/corrections.json')
CENSUS_YEARS = ('1901', '1911', '1926')
LOGAINM_CREDIT = 'Irish-language placename data by Logainm, Government of Ireland, licensed under CC BY 4.0.'
NAT_ARCHIVES = 'https://nationalarchives.ie/collections/search-the-census/'
INDEX_MARK = '<!-- generated: donegal-townlands index -->'


def load(p):
    with open(p, encoding='utf-8') as h:
        return json.load(h)


def esc(t): return t.replace('&', '&amp;').replace('<', '&lt;')
def q(t): return htmllib.escape(str(t), quote=True)




def case_dir(name, root=None):
    """The folder of one case: a townland's (townlands/<name>) or a settlement's (settlements/<name>). The two never
    share a slug (tests/test_settlements.py)."""
    root = root or ROOT
    s = root / 'settlements' / name
    return s if (s / 'place.json').is_file() and not (root / 'townlands' / name).is_dir() else root / 'townlands' / name


def case_state(base):
    """Return (state, missing_files) for a case folder."""
    missing = [f for f in NEEDED if not (base / f).is_file()]
    if not missing:
        return 'ready', []
    if any((base / f).is_file() for f in EVIDENCE):
        return 'partial', missing
    return 'empty', missing
















# Where each published census return can be opened. The patterns are the National
# Archives of Ireland viewer URLs, copied from GRA docs/repositories.md v1.6
# (Sources 3 to 5). Only the URL patterns are taken, no data. {ref} is the
# row's ref: the first image id for 1901 and 1911, the aform_name for 1926.
CENSUS_URLS = {
    '1901': 'https://nationalarchives.ie/collections/search-the-census/view-pdf/?doc={ref}',
    '1911': 'https://nationalarchives.ie/collections/search-the-census/view-pdf/?doc={ref}',
    '1926': 'https://nationalarchives.ie/collections/search-the-1926-census/view-1926-pdf/?doc={ref}',
}






def media_for(name):
    """The case's checked media (tools/media.py) plus the repo's CDN base address."""
    base = case_dir(name)
    base_url, config_errors = media.read_config(ROOT / 'townlands')
    found = media.load_case(base, base_url, media.family_names(base))
    found['errors'] = config_errors + found['errors']
    found['base_url'] = base_url
    return found


def copy_media(name, found):
    """Copy the images the page uses, unchanged, to docs/<name>/media/. Nothing is copied
    when a CDN base address is set, and nothing is ever deleted."""
    if found['base_url']:
        return 0
    src, dest = case_dir(name) / 'media', ROOT / 'docs' / name / 'media'
    copied = 0
    for file in sorted({r['file'] for r in found['rows']}):
        target = dest / file
        if target.is_file() and target.read_bytes() == (src / file).read_bytes():
            continue
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src / file, target)
        copied += 1
    return copied




INDEX_TAGS = {'ready': 'Records Held', 'partial': 'Records Held', 'empty': 'Townland Record'}
INDEX_FOOTER = 'Placename data sourced from Logainm (Government of Ireland) & historical cartographic surveys. ' + LOGAINM_CREDIT
BOUNDARY_FILE = ROOT / 'data' / 'processed' / 'places' / 'townland_boundaries.geojson'
BOUNDARY_CREDIT = 'Townland boundaries \u00a9 Tailte \u00c9ireann, CC BY 4.0'
DED_FILE = ROOT / 'data' / 'processed' / 'places' / 'ded_boundaries.geojson'
DED_LABEL_FILE = ROOT / 'data' / 'reference' / 'ded_label_positions.csv'


def load_ded_labels():
    """Hand-checked label points, as {ded_id: [latitude, longitude]} (data/reference/ded_label_positions.csv)."""
    if not DED_LABEL_FILE.is_file():
        return {}
    with DED_LABEL_FILE.open(encoding='utf-8-sig', newline='') as h:
        return {r['ded_id']: [float(r['latitude']), float(r['longitude'])] for r in csv.DictReader(h)}


def load_outlines():
    """Townland outlines from tools/fetch_townland_boundaries.py, as {logainm_id: geometry}. An empty dict when the
    file is absent, so a checkout without it builds exactly as before (DECISIONS.md, 2026-11-22)."""
    if not BOUNDARY_FILE.is_file():
        return {}
    gj = json.loads(BOUNDARY_FILE.read_text(encoding='utf-8'))
    return {str(f['properties']['logainm_id']): f['geometry'] for f in gj.get('features', []) if f.get('geometry')}


def load_ded_outlines():
    """DED outlines from tools/build_ded_boundaries.py, as a list of GeoJSON features (empty when the file is absent)."""
    if not DED_FILE.is_file():
        return []
    gj = json.loads(DED_FILE.read_text(encoding='utf-8'))
    labels = load_ded_labels()
    for f in gj.get('features', []):
        if str(f['properties']['ded_id']) not in labels:
            print('warning: no label position for %s DED, add a row to data/reference/ded_label_positions.csv'
                  % f['properties']['name_en'], file=sys.stderr)
    return [{'type': 'Feature',
             'properties': {'ded_id': f['properties']['ded_id'], 'name': f['properties']['name_en'],
                            'name_ga': f['properties'].get('name_ga', ''), 'townlands': f['properties']['townlands'],
                            'label': labels.get(str(f['properties']['ded_id']))},
             'geometry': f['geometry']} for f in gj.get('features', []) if f.get('geometry')]


KIND = {'ready': 'census', 'partial': 'census', 'empty': 'record'}   # one colour for every townland with records (DECISIONS.md, 2026-11-30)


def index_page(entries, template, deds=None, parishes=None):
    """The index page: a satellite map and a card for each case, from engine/index.html. entries are dicts with
    slug, name, state, name_ga, lat, lng and doc (True when docs/data/<slug>.js exists). Where a case is on the
    map depends only on what is known of its place: its outline, or failing that its point, whatever its state.
    A case with neither gets a card and nothing on the map. A case with a story opens it; a case without one has a card and no link. deds is a list of DED outline features:
    with them the map opens on the DEDs and shows the townlands once the view is close enough (DECISIONS.md,
    2026-11-22); without them it shows every townland at once."""
    entries = sorted(entries, key=lambda e: e['name'].casefold())
    cards = []
    for e in entries:
        main = './story.html?t=%s' % q(e['slug']) if e.get('doc') else ''
        where = (' data-lat="%s" data-lng="%s"' % (q(e['lat']), q(e['lng']))) if e['lat'] and e['lng'] else ''
        ga = '<div class="card-ga">%s</div>' % q(e['name_ga']) if e['name_ga'] else ''
        links = '<a class="pill main" href="%s">Zoom to %s</a>' % (main, 'town' if e.get('settlement') else 'townland') if main else ''
        name_link = ('<a class="card-en" href="%s">%s</a>' % (main, q(e['name']))) if main else '<span class="card-en">%s</span>' % q(e['name'])
        if e.get('summary'):
            held = '<ul class="card-sum">%s</ul>' % ''.join(
                '<li><b>%s</b> %s</li>' % (q(k), q(v)) for k, v in e['summary'])
        else:
            held = '<p class="card-sum none">No records held yet, only the place name from Logainm.</p>'
        place = (parishes or {}).get('townlands', {}).get(e['slug'])
        if place:
            catholic = place['catholic'] if place['catholic'] else 'Not assigned'
            if place['baptisms']:
                catholic += ', Tawnawilly baptism entries: %d' % place['baptisms']
            held += '<ul class="card-sum card-places">%s</ul>' % ''.join(
                '<li><b>%s</b> %s</li>' % (q(k), q(v)) for k, v in
                (('Civil parish', place['civil']), ('DED', place['ded']), ('Catholic parish', catholic)))
        cards.append(
            '        <article class="townland-card" data-slug="%s" data-name="%s"%s>\n'
            '            %s\n'
            '            %s\n'
            '            %s\n'
            '            <div class="card-foot">\n'
            '                <span class="card-tag">%s</span>\n'
            '                %s\n'
            '            </div>\n'
            '        </article>\n' % (q(e['slug']), q(e['name']), where, name_link, ga, held, 'Town' if e.get('settlement') else INDEX_TAGS[e['state']], links))
    features = []
    place_of = (parishes or {}).get('townlands', {})
    for e in entries:
        point = bool(e['lat'] and e['lng'])
        if not (point or e.get('outline')):
            continue                                 # no known geography: never invent one
        props = {'name': e['name'], 'name_ga': e['name_ga'], 'slug': e['slug'], 'kind': KIND[e['state']],
                 'doc': bool(e.get('doc')), 'settlement': bool(e.get('settlement')), 'ded': str(e.get('ded', '')),
                 'href': './story.html?t=%s' % e['slug'] if e.get('doc') else ''}
        if place_of.get(e['slug']):
            props.update(place_of[e['slug']])
        if e.get('outline'):
            props['outline'] = e['outline']          # drawn instead of the dot; the point stays as the centre
        features.append({'type': 'Feature', 'properties': props,
                         'geometry': {'type': 'Point', 'coordinates': [float(e['lng']), float(e['lat'])]} if point else None})
    collection = {'type': 'FeatureCollection', 'features': features}
    if deds:
        collection['deds'] = deds
    if deds and parishes:
        collection['civil'], collection['catholic'] = parishes['civil'], parishes['catholic']
    if deds or any(f['properties'].get('outline') for f in features):
        collection['attribution'] = BOUNDARY_CREDIT
    geo = json.dumps(collection, ensure_ascii=False).replace('</', '<\\/')
    return (template.replace('__MARK__', INDEX_MARK).replace('__COUNT__', str(len(entries)))
                    .replace('__FOOTER__', q(INDEX_FOOTER))
                    .replace('__GEOJSON__', geo).replace('__CARDS__', ''.join(cards)))


def write_index(entries):
    """Rewrite docs/index.html from engine/index.html. Never edit docs/index.html by hand."""
    page = index_page(entries, (ROOT / 'engine' / 'index.html').read_text(encoding='utf-8'), load_ded_outlines(),
                      parish_layers.load(entries))
    (ROOT / 'docs').mkdir(exist_ok=True)
    (ROOT / 'docs' / 'index.html').write_text(page, encoding='utf-8')
    states = [e['state'] for e in entries]
    print('wrote docs/index.html:', len(entries), 'places on the map index (%d studies, %d with census, %d place records)'
          % (states.count('ready'), states.count('partial'), states.count('empty')))


def case_summary(base, label, today=None, settlement=False):
    """What the project holds for one case, as (source, detail) pairs for the index card. Counts only, taken from
    the same files the pages are built from: the census returns, the Griffith's transcription or index, the
    published baptisms (so the 100-year rule has already been applied) and the images.
    A case with only a Logainm place record returns an empty list."""
    out = []
    rec = base / 'records'
    census = load(rec / 'census.json') if (rec / 'census.json').is_file() else {}
    held = [(y, len(census[y])) for y in sorted(census) if census[y]]
    if held:
        out.append(('Census', ', '.join('%s (%d %s)' % (y, n, 'person' if n == 1 else 'people') if i == 0
                                        else '%s (%d)' % (y, n) for i, (y, n) in enumerate(held))))
    rows = 0
    if (base / 'content.json').is_file():
        rows = len((load(base / 'content.json').get('griffiths') or {}).get('rows') or [])
    if rows:
        out.append(("Griffith's Valuation", '%d entries transcribed' % rows))
    elif (rec / 'griffiths_index.json').is_file():
        n = len(load(rec / 'griffiths_index.json').get('rows') or [])
        if n:
            out.append(("Griffith's Valuation", '%d entries in the index' % n))
    if settlement:                       # register entries are filed by townland name, so a town of the same name would borrow the townland's
        return out
    try:
        from tools import events as bt
    except ImportError:                  # run as a script: python tools/build.py
        import events as bt
    found = bt.baptism_events(label, today or datetime.date.today())[0]
    weddings = bt.marriage_events(label, today or datetime.date.today())[0]
    for key in dict.fromkeys([e['register'] for e in found] + [e['register'] for e in weddings]):
        n = sum(1 for e in found if e['register'] == key)
        m = sum(1 for e in weddings if e['register'] == key)
        what = ' and '.join(x for x in (
            '%d %s' % (n, 'baptism' if n == 1 else 'baptisms') if n else '',
            '%d %s' % (m, 'marriage' if m == 1 else 'marriages') if m else '') if x)
        out.append(('Parish register', '%s, %s (NLI)' % (what, bt.REGISTERS[key]['parish'])))
    media = base / 'media' / 'media.csv'
    if media.is_file():
        with media.open(encoding='utf-8-sig', newline='') as h:
            n = sum(1 for r in csv.DictReader(h) if (r.get('file') or '').strip() and (r.get('scope') or '').strip() != 'census')   # census forms are records, not photographs
        if n:
            out.append(('Images', '%d' % n))
    return out


def index_entries():
    """One dict for every case that has a name to show."""
    entries = []
    outlines = load_outlines()
    for base in sorted((ROOT / 'townlands').iterdir()):
        if not base.is_dir():
            continue
        state = case_state(base)[0]
        place = load(base / 'place.json') if (base / 'place.json').is_file() else {}
        if (base / 'townland.json').is_file():
            label = load(base / 'townland.json').get('name', base.name)
        elif place:
            label = place.get('name_en') or base.name
        else:
            continue
        entries.append({'slug': base.name, 'name': label, 'state': state, 'name_ga': place.get('name_ga', ''),
                        'lat': place.get('latitude', ''), 'lng': place.get('longitude', ''),
                        'outline': outlines.get(str(place.get('logainm_id', ''))), 'ded': place.get('ded_id', ''),
                        'doc': (ROOT / 'docs' / 'data' / (base.name + '.js')).is_file(),
                        'summary': case_summary(base, label)})
    entries += settlement_entries()
    return entries


def town_centre(town_id, place):
    """Where to put a town on the map: the middle of its streets (median of their Logainm points), because the
    town's own Logainm point can sit at the edge of the built-up area (Donegal's is about 500 m from the Diamond).
    Falls back to the town's own point when no street has one. The place record keeps the Logainm point unchanged."""
    pts = [(float(r['latitude']), float(r['longitude'])) for r in parish_layers.rows(ROOT / 'data' / 'processed' / 'places' / 'places.csv')
           if r.get('parent_id') == str(town_id) and r.get('latitude') and r.get('longitude')]
    if not pts:
        return place.get('latitude', ''), place.get('longitude', '')
    mid = lambda v: sorted(v)[len(v) // 2] if len(v) % 2 else sum(sorted(v)[len(v) // 2 - 1:len(v) // 2 + 1]) / 2
    return repr(mid([p[0] for p in pts])), repr(mid([p[1] for p in pts]))


def settlement_entries():
    """A town or village with records of its own (settlements/<slug>/), shown as one point at its Logainm centre.
    It is named '<name> Town' on the page so it is not mistaken for a townland of the same name. Its outline is added
    only when one has been obtained; none is invented."""
    out = []
    root = ROOT / 'settlements'
    for base in sorted(root.iterdir()) if root.is_dir() else []:
        if not (base / 'place.json').is_file():
            continue
        place = load(base / 'place.json')
        name = place.get('name_en') or base.name
        lat, lng = town_centre(place.get('logainm_id', ''), place)
        out.append({'slug': base.name, 'name': '%s Town' % name if place.get('place_type') == 'town' else name,
                    'state': 'partial', 'settlement': True, 'name_ga': place.get('name_ga', ''),
                    'lat': lat, 'lng': lng, 'outline': None,
                    'ded': place.get('ded_id', ''), 'doc': (ROOT / 'docs' / 'data' / (base.name + '.js')).is_file(),
                    'summary': case_summary(base, name, settlement=True)})
    return out


def main(argv):
    if argv:
        sys.exit(__doc__)
    entries = index_entries()
    write_index(entries)
    print('%d of %d places have a story page.' % (sum(1 for e in entries if e.get('doc')), len(entries)))


if __name__ == '__main__':
    main(sys.argv[1:])
