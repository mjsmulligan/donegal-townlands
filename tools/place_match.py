"""The one place matcher: a place as written to a Logainm townland.

Census attachment, the civil records, the register normalisation and the register checks all use it, so a spelling
agreed once applies to every source. data/reference/place_aliases.csv holds each spelling that is not a townland's
own name. A spelling is discussed with the user before it is added, so every row applies.

    alias       the spelling as written in a source
    logainm_id  the townland it stands for
    townland    that townland's name, for reading
    authority   who agreed it
    basis       why
    added       the date the row was added
    notes       anything else

Matching ignores case, accents, spaces and punctuation. Nothing is guessed, and the written value is never changed.

A source can narrow the candidates with the place layer's own data, so the same spelling is resolved in the context
the source gives it:

    scope   a set of Logainm IDs that are the only candidates (a census DED)
    prefer  a set of Logainm IDs that settle a name shared by more than one townland (a register's civil parish).
            A name with no candidate in `prefer` is resolved as if it were not given.

`keyer` is the comparison key. The default ignores case, accents, spaces and punctuation; a source that has reviewed
decisions made under a stricter comparison (the census: case, accents and whitespace only) passes its own, so no
reviewed match changes. `townlands`, `aliases` and `resolve` must be given the same keyer.

`townland_ids()` builds such a set from places.csv.
"""
import csv
import pathlib
import re
import unicodedata

ROOT = pathlib.Path(__file__).resolve().parent.parent
PLACES = ROOT / 'data' / 'processed' / 'places' / 'places.csv'
ALIASES = ROOT / 'data' / 'reference' / 'place_aliases.csv'
# The civil parish each parish register covers. A name shared by two townlands is settled by it (see `prefer`).
REGISTER_PARISH = {'drumhome': '785', 'tawnawilly': '784'}
FIELDS = ['alias', 'logainm_id', 'townland', 'authority', 'basis', 'added', 'notes']
# What an alias may stand for. The column is still called `townland`, and holds the target's name. A street alias
# only applies inside its town: resolve it with `scope=street_ids(town_id)`.
ALIAS_TARGETS = ('townland', 'town', 'street')


def key(text):
    text = unicodedata.normalize('NFKD', text or '')
    return re.sub(r'[^a-z]', '', ''.join(c for c in text if not unicodedata.combining(c)).casefold())


def read_csv(path):
    path = pathlib.Path(path)
    if not path.is_file():
        return []
    with path.open(encoding='utf-8-sig', newline='') as h:
        return list(csv.DictReader(h))


def by_name(kinds, path=PLACES, keyer=None, rows=None):
    """{place key: [(logainm_id, name_en)]} for every held place of the given types (from `rows` if already read).

    Types are townland, town and street. A street name is only meaningful inside its town (many towns have a Main
    Street), so a caller resolving streets passes `scope=street_ids(town_id)` to `resolve`."""
    keyer = keyer or key
    out = {}
    for r in (read_csv(path) if rows is None else rows):
        if r.get('place_type') in kinds:
            out.setdefault(keyer(r['name_en']), []).append((r['logainm_id'], r['name_en']))
    return out


def townlands(path=PLACES, keyer=None, rows=None):
    """{place key: [(logainm_id, name_en)]} for every Logainm townland held (from `rows` if they are already read)."""
    return by_name(('townland',), path, keyer, rows)


def street_ids(town_id, path=PLACES, rows=None):
    """The set of Logainm IDs of the streets of one town."""
    return {r['logainm_id'] for r in (read_csv(path) if rows is None else rows)
            if r.get('place_type') == 'street' and r.get('parent_id') == str(town_id)}


def aliases(path=ALIASES, keyer=None):
    """{place key: alias row}."""
    keyer = keyer or key
    return {keyer(r['alias']): r for r in read_csv(path)}


def townland_ids(path=PLACES, civil_parish_id=None, ded_ids=None):
    """The set of Logainm IDs of the townlands in a civil parish and/or in any of the given DEDs."""
    out = set()
    for r in read_csv(path):
        if r.get('place_type') != 'townland':
            continue
        if civil_parish_id is not None and r.get('civil_parish_id') != str(civil_parish_id):
            continue
        if ded_ids is not None and r.get('ded_id') not in {str(d) for d in ded_ids}:
            continue
        out.add(r['logainm_id'])
    return out


def resolve(text, held, alias_rows, scope=None, prefer=None, keyer=None, first_segment=False):
    """(logainm_id, townland, status) for a place as written: exact, alias, ambiguous (the name belongs to more than
    one candidate townland), unmatched, or ('', '', '') when nothing is written.

    `scope` limits the candidates to those IDs, for exact names and aliases alike. `prefer` only chooses between
    townlands that share the name: when exactly one of them is in `prefer`, that one is the answer.

    `first_segment` is for a residence written as a townland followed by a wider place ("Meenadreen, Donegal",
    "Cullionboy, Barnesmore"). When the whole text is unmatched, the part before the first comma is tried, with the same
    scope, prefer and keyer, and the answer is exactly what that part would give. It is off by default so that
    sources with reviewed decisions (the census) are unchanged. The written value is never changed."""
    if not (text or '').strip():
        return '', '', ''
    k = (keyer or key)(text)
    hits = held.get(k, [])
    if scope is not None:
        hits = [h for h in hits if h[0] in scope]
    if len(hits) > 1 and prefer is not None:
        near = [h for h in hits if h[0] in prefer]
        if near:
            hits = near
    if len(hits) == 1:
        return hits[0][0], hits[0][1], 'exact'
    if len(hits) > 1:
        return '', '', 'ambiguous'
    a = alias_rows.get(k)
    if a and (scope is None or a['logainm_id'] in scope):
        return a['logainm_id'], a['townland'], 'alias'
    if first_segment and ',' in text:
        head = text.split(',', 1)[0]
        if head.strip():
            return resolve(head, held, alias_rows, scope=scope, prefer=prefer, keyer=keyer)
    return '', '', 'unmatched'


def check(path=ALIASES, places=PLACES):
    """Problems with the alias file, as a list of messages. Empty means fine."""
    path = pathlib.Path(path)
    if not path.is_file():
        return []
    with path.open(encoding='utf-8-sig', newline='') as h:
        header = next(csv.reader(h), [])
    if header != FIELDS:
        return [f'place_aliases.csv header is {header}, expected {FIELDS}']
    exact = townlands(places)
    names = {r['logainm_id']: r['name_en'] for r in read_csv(places) if r.get('place_type') in ALIAS_TARGETS}
    kinds = {r['logainm_id']: r.get('place_type') for r in read_csv(places)}
    errors, seen = [], set()
    for i, r in enumerate(read_csv(path), 2):
        where = f'place_aliases.csv line {i} ({r.get("alias")})'
        k = key(r['alias'])
        if k in seen:
            errors.append(where + ': alias repeats')
        seen.add(k)
        lid = r['logainm_id']
        if lid not in kinds:
            errors.append(where + f': logainm_id {lid} is not in places.csv')
        elif lid not in names:
            errors.append(where + f': logainm_id {lid} is a {kinds[lid] or "place"}, not a townland, town or street')
        elif (r.get('townland') or '') != names[lid]:
            errors.append(where + f': townland is "{r.get("townland")}" but logainm_id {lid} is "{names[lid]}"')
        if k in exact:
            errors.append(where + ': the alias is already the exact name of a townland')
        for field in ('authority', 'basis'):
            if not (r.get(field) or '').strip():
                errors.append(where + ': needs ' + field)
    return errors
