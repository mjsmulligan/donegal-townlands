"""Checks on the committed data files that have no tool of their own. Called by tools/validate.py.

Each check returns a list of problems, empty when the data is fine, the same as the check_repo functions in
the tools. These used to be unit tests that read the real files; they are here so one command checks the
data and the test suite checks code only."""
import collections
import csv
import importlib.util
import json
import pathlib
import shutil
import tempfile

try:
    from tools import (attach_census, build, build_ded_boundaries, civil_add, civil_records, logainm,
                       parishes, register_places_check)
except ImportError:                  # run from tools/: python tools/validate.py
    import attach_census
    import build
    import build_ded_boundaries
    import civil_add
    import civil_records
    import logainm
    import parishes
    import register_places_check

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _rows(path, encoding='utf-8-sig'):
    with open(path, encoding=encoding, newline='') as handle:
        return list(csv.DictReader(handle))


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------- Ballintra

BALLINTRA_ID = '13776'
BALLINTRA_LABELS = ('Ballintra', 'Ballintra Town', 'Ballintra Town (part of)')
BALLINTRA_YEARS = ('1901', '1911', '1926')


def ballintra():
    """NAI labels the town three ways; all belong to one Logainm townland. Every label is accepted in the
    spelling review, every source row is attached once, and no second Ballintra townland record exists."""
    case = ROOT / 'townlands' / 'ballintra' / 'records'
    if not case.is_dir():
        return []
    problems = []
    review = attach_census.read_review()
    for year in ('1911', '1926'):
        for label in BALLINTRA_LABELS[1:]:
            row = review.get(('Ballintra', year, label))
            if row is None:
                problems.append(f'ballintra: {label} {year} is missing from the spelling review')
            elif row['status'] != 'accepted' or row['accepted_logainm_id'] != BALLINTRA_ID:
                problems.append(f'ballintra: {label} {year} is not accepted for {BALLINTRA_ID}')
    census = json.loads((case / 'census.json').read_text(encoding='utf-8'))
    match = json.loads((case / 'census_match.json').read_text(encoding='utf-8'))['years']
    for year in BALLINTRA_YEARS:
        source = [r for r in _rows(ROOT / 'data' / 'source' / 'census' / f'Ballintra_{year}.csv')
                  if r['townland'] in BALLINTRA_LABELS]
        if len(census[year]) != len(source):
            problems.append(f'ballintra {year}: {len(census[year])} people attached, {len(source)} source rows')
        labelled = collections.Counter(r['townland'] for r in source)
        attached = {s['spelling']: s['rows'] for s in match[year]['spellings']}
        if dict(labelled) != attached:
            problems.append(f'ballintra {year}: labels attached do not match the source')
    places = _rows(ROOT / 'data' / 'processed' / 'places' / 'places.csv', 'utf-8')
    towns = [r['logainm_id'] for r in places if r['place_type'] == 'townland' and r['name_en'].startswith('Ballintra')]
    if towns != [BALLINTRA_ID]:
        problems.append(f'ballintra: townland records are {towns}, expected [{BALLINTRA_ID}]')
    return problems


# ---------------------------------------------------------------- civil records

def civil_files_round_trip():
    """Every committed civil file is written back byte for byte by the tool that writes them, so a
    hand edit that the tool would undo is found."""
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        for name, columns in civil_records.COLUMNS.items():
            source = civil_records.DIR / (name + '.csv')
            if not source.is_file():
                continue
            _head, rows = civil_records.read(source)
            out = pathlib.Path(tmp) / (name + '.csv')
            civil_add.write_rows(out, columns, rows)
            if out.read_bytes() != source.read_bytes():
                problems.append(f'civil records: {name}.csv is not in the form the tool writes; run the tool or fix by hand')
    return problems


def civil_beats_have_panels():
    """Every family civil beat in a committed story carries its transcript rows."""
    problems = []
    for path in sorted((ROOT / 'townlands').glob('*/records/story.json')):
        for chapter in json.loads(path.read_text(encoding='utf-8'))['chapters']:
            for beat in chapter['beats']:
                if beat['kind'] == 'familycivil' and not (beat.get('transcript') or {}).get('rows'):
                    problems.append(f"{path.parent.parent.name}: civil beat {beat['id']} has no transcript panel")
    return problems


# ---------------------------------------------------------------- places and outlines

def ded_outlines():
    """Every DED in the place register that has townlands has one shape, with its name and counts."""
    problems = []
    geo = json.loads(pathlib.Path(build.DED_FILE).read_text(encoding='utf-8'))
    rows = _rows(ROOT / 'data' / 'processed' / 'places' / 'places.csv')
    towns = [r for r in rows if r['place_type'] == 'townland']
    names = {r['logainm_id']: r['name_en'] for r in rows if r['place_type'] == 'ded'}
    count = collections.Counter(r['ded_id'] for r in towns)
    outlined = build.load_outlines()
    have = collections.Counter(r['ded_id'] for r in towns if r['logainm_id'] in outlined)
    shapes = {str(f['properties']['ded_id']): f['properties'] for f in geo['features']}
    if len(shapes) != len(geo['features']):
        problems.append('DED outlines: a DED appears twice')
    if set(shapes) != set(have):
        problems.append(f'DED outlines: shapes differ from DEDs with outlined townlands: {sorted(set(shapes) ^ set(have))}')
    for ded, p in shapes.items():
        if not p['name_en'] or p['name_en'] != names.get(ded):
            problems.append(f'DED outlines: {ded} has name {p["name_en"]!r}, the register has {names.get(ded)!r}')
        if p['townlands'] != count[ded] or p['with_outline'] != have[ded] or p['townlands'] <= 0:
            problems.append(f'DED outlines: {ded} counts are out of date; run python tools/build_ded_boundaries.py')
    return problems


def townland_outlines():
    """Every committed townland outline is a polygon keyed by its Logainm id."""
    problems = []
    outlines = build.load_outlines()
    if not outlines:
        problems.append('townland outlines: none loaded')
    for key, shape in outlines.items():
        if not str(key).isdigit():
            problems.append(f'townland outlines: key {key!r} is not a Logainm id')
        if shape.get('type') not in ('Polygon', 'MultiPolygon'):
            problems.append(f'townland outlines: {key} is a {shape.get("type")}')
    return problems


def place_table():
    """The committed place table carries every verified correction and a row for every DED a townland names."""
    problems = []
    rows = {str(r['logainm_id']): r for r in logainm.read_places()}
    for c in logainm.read_corrections():
        row = rows.get(c['logainm_id'])
        if row is None or row[c['field']] != c['corrected_value']:
            problems.append(f"place table: correction for {c['name_en']} is not applied")
    missing = logainm.missing_parents(logainm.read_places())
    if missing:
        problems.append(f'place table: DED rows missing, re-run the Logainm snapshot workflow with these ids: {missing}')
    return problems


def catholic_parishes():
    """Every townland in a listed civil parish has a Catholic parish on the map index, and the layers hold only
    the three parishes the project studies."""
    problems = []
    places = parishes.rows(parishes.PLACES / 'places.csv')
    cases = {r['logainm_id']: r['case_path'].split('/')[-1] for r in parishes.rows(parishes.PLACES / 'townland_cases.csv')}
    listed = {r['civil_parish_id'] for r in parishes.rows(parishes.ROOT / 'data/reference/civil_parishes.csv')}
    outlines = build.load_outlines()
    entries = [{'slug': cases[p['logainm_id']], 'outline': outlines.get(p['logainm_id'])}
               for p in places if p['place_type'] == 'townland' and p['logainm_id'] in cases]
    out = parishes.load(entries)
    for p in places:
        slug = cases.get(p['logainm_id'])
        if slug and p['civil_parish_id'] in listed and not out['townlands'][slug]['catholic']:
            problems.append(f'parishes: {slug} is in a listed civil parish but has no Catholic parish')
    civil = {f['properties']['name'] for f in out['civil']}
    if not civil <= {'Donegal', 'Drumhome', 'Killymard'}:
        problems.append(f'parishes: unexpected civil parish layers {sorted(civil)}')
    return problems


def drumhome_register_aliases():
    """Every Drumhome register alias points to a townland of the parish."""
    problems = []
    ctx = register_places_check.load()
    names = {n for group in ctx.parish.all.values() for n in group}
    for r in _rows(ROOT / 'data' / 'reference' / 'place_aliases.csv'):
        if 'Drumhome parish register' in r['basis'] and r['townland'] not in names:
            problems.append(f"place aliases: {r['alias']} points to {r['townland']}, not a townland of the parish")
    return problems


# ---------------------------------------------------------------- parish registers

def drumhome_normalised():
    """Each raw Drumhome row has one normalised row in the same order, the committed files equal a fresh
    build, and building never changes the raw files."""
    problems = []
    base = ROOT / 'data' / 'source' / 'nli_parish' / 'drumhome' / 'normalised'
    dn = _load_module('drumhome_build_normalised', base / 'build_normalised.py')
    raw_names = ('drumhome_baptisms_raw.csv', 'drumhome_marriages_raw.csv')
    before = [(dn.RAW / n).read_bytes() for n in raw_names]
    out = dn.build()
    if before != [(dn.RAW / n).read_bytes() for n in raw_names]:
        problems.append('drumhome: building changed the raw files')
    for name, raw_name in (('drumhome_baptisms_normalised.csv', raw_names[0]),
                           ('drumhome_marriages_normalised.csv', raw_names[1])):
        raw_ids = [r['row_id'] for r in _rows(dn.RAW / raw_name)]
        norm_ids = [r['row_id'] for r in csv.DictReader(out[name].splitlines())]
        if raw_ids != norm_ids:
            problems.append(f'drumhome: {name} does not hold one row for each raw row in order')
    if dn.main(['--check']) != 0:
        problems.append('drumhome: committed normalised files are out of date; run build_normalised.py')
    return problems


def tawnawilly_normalised():
    """The committed Tawnawilly normalised files equal a fresh build, and every override names a real row and field."""
    problems = []
    norm = ROOT / 'data' / 'source' / 'nli_parish' / 'tawnawilly' / 'normalised'
    bn = _load_module('tawnawilly_build_normalised', norm / 'build_normalised.py')
    ids = {}
    for kind in ('baptisms', 'marriages'):
        path = norm / f'tawnawilly_{kind}_normalised.csv'
        if path.read_text(encoding='utf-8') != bn.build(kind):
            problems.append(f'tawnawilly: {kind} are out of date; run build_normalised.py')
        for r in _rows(path, 'utf-8'):
            ids[r['row_id']] = r
    for o in _rows(norm / 'overrides.csv', 'utf-8'):
        if o['row_id'] not in ids:
            problems.append(f"tawnawilly: override names a row that does not exist: {o['row_id']}")
        elif o['field'] not in ids[o['row_id']]:
            problems.append(f"tawnawilly: override {o['row_id']} names a field that does not exist: {o['field']}")
        elif not o['basis'].strip():
            problems.append(f"tawnawilly: override {o['row_id']} has no basis")
    for r in _rows(norm / 'tawnawilly_baptisms_normalised.csv', 'utf-8'):
        # a place read as the town takes the Logainm town ID, never the townland Donegal (14030)
        if r['townland'] == 'Donegal Town' and r['logainm_id'] != '1414072':
            problems.append(f"tawnawilly: {r['row_id']} is written as the town but carries id {r['logainm_id']}")
    return problems


def check_all():
    problems = []
    for check in (ballintra, civil_files_round_trip, civil_beats_have_panels, ded_outlines, townland_outlines,
                  place_table, catholic_parishes, drumhome_register_aliases, drumhome_normalised, tawnawilly_normalised):
        try:
            problems += check()
        except Exception as exc:   # a check that cannot run is a failure, named
            problems.append(f'{check.__name__}: could not run: {type(exc).__name__}: {exc}')
    return problems
