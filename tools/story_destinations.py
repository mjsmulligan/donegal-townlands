"""The exploration hub of a townland story (docs/TOWNLAND_STORY_SPEC.md).

Two things live here, both pure:

  census_exploration  the household by household account of one census return, or nothing when the held
                      return is not complete enough to walk through
  explore_block       the destinations the hub offers, read from the beats the story publishes. There is no
                      list of destinations kept by hand and no publication status of its own: a destination
                      exists exactly when the published story holds the moments it opens

The player draws the hub from this and holds no availability rule of its own."""
import re

# The census years that have a household exploration. A year is offered for a townland only when its held return
# is complete enough to walk through (usable, below).
CENSUS_EXPLORATIONS = ('1901', '1911', '1926')

GROUPS = (('people', 'People and families', 'the families who lived here'),
          ('records', 'Historical records', 'the historical records that survive'),
          ('place', 'Place and landscape', 'its landscape'),
          ('visual', 'Visual history', 'its photographs'))


def households(rows):
    """The households of one return, in the order the return lists them: [(number, members)]."""
    found = {}
    for p in rows or []:
        found.setdefault(p.get('h'), []).append(p)
    return list(found.items())


def usable(event, rows):
    """True when the held people of a return agree with the published census event and every household can be
    shown: each has a number, and everyone in it has a name. Anything less and there is no exploration."""
    found = households(rows)
    sizes = (event or {}).get('household_sizes')
    if not found or not sizes:
        return False
    if [len(m) for _, m in found] != list(sizes):
        return False
    return all(h not in (None, '') and all(_name(p) for p in members) for h, members in found)


def _name(p):
    return f"{str(p.get('f', '')).strip()} {str(p.get('s', '')).strip()}".strip()


def _age(p):
    """The age as returned, or nothing where the return gives none."""
    a = p.get('a')
    return '' if a is None else str(a)


def _house(number):
    """A house number as shown: 1926 pads it with noughts."""
    return str(number).lstrip('0') or '0'


def _head_of(members):
    return next((p for p in members if str(p.get('r', '')).lower().startswith('head')), None)


def household_events(slug, event, rows):
    """One event for each household of a usable return, for the beats to cite. Derived in memory from the held
    rows; nothing is written back."""
    if not usable(event, rows):
        return []
    y = event['date']['label']
    out = []
    for number, members in households(rows):
        head = _head_of(members)
        who = f', headed by {_name(head)}' if head else ''
        n = len(members)
        out.append({'id': f'{slug}:household:{y}:{number}', 'type': 'household', 'milestone': False,
                    'date': event['date'], 'sort': event['sort'], 'approximate_sort': event.get('approximate_sort', False),
                    'title': f'Household {_house(number)} in {y}',
                    'text': f"A household of {n} {'person' if n == 1 else 'people'}{who}.",
                    'people': [], 'media': [], 'number': number, 'head': _name(head) if head else '',
                    'age': _age(head) if head else '', 'members': members,
                    'association': event['association'], 'source': event.get('source') or {}})
    return out


def household_transcript(ev, town):
    y = ev['date']['label']
    return {'title': f"Household {_house(ev['number'])}, {town}, {y}", 'refhead': 'Relation to head', 'renthead': 'Age',
            'rows': [{'ref': m.get('r', ''), 'name': _name(m), 'rent': _age(m), 'note': ''}
                     for m in ev['members']],
            'credit': f'As returned in the {y} census, spellings as recorded. National Archives of Ireland.'}


def index_transcript(events, ids, town):
    """The households as a list to choose from. `to` names the beat a row opens."""
    y = events[0]['date']['label']
    return {'title': f'Households of {town}, {y}: choose one', 'refhead': 'House', 'renthead': 'People',
            'rows': [{'ref': _house(e['number']), 'name': e['head'] or 'No head returned', 'rent': str(len(e['members'])),
                      'note': '', 'to': i} for e, i in zip(events, ids)],
            'credit': f'Heads of household as returned in the {y} census. National Archives of Ireland.'}


def explore_block(doc):
    """The destinations of one story, read from its beats. A family is a thread the story publishes. A census
    exploration is a source track. The other destinations are townland moments of one kind, offered only when
    there is something on the page to look at."""
    beats = [b for c in doc['chapters'] for b in c['beats']]
    tracks, townland = {}, []
    for b in beats:
        if b.get('thread'):
            tracks.setdefault(b['thread']['id'], []).append(b)
        else:
            townland.append(b)
    out = []

    def add(ident, kind, group, label, found, play=True):
        if found:
            out.append({'id': ident, 'type': kind, 'group': group, 'label': label,
                        'beats': [b['id'] for b in found], 'play': play})

    for ident, found in tracks.items():
        if ':source:' not in ident:
            add(ident, 'family', 'people', found[0]['thread']['label'], found)

    def of(*kinds):
        return [b for b in townland if b['kind'] in kinds]

    def seen(found):
        return found if any(b.get('transcript') or b.get('media') or b.get('lists') for b in found) else []

    slug = doc['slug']
    add(f'{slug}:records:estate', 'estate', 'records', 'Estate records', seen(of('estate')))
    add(f'{slug}:records:valuation', 'valuation', 'records', "Griffith's Valuation", seen(of('valuation')))
    for ident, found in tracks.items():
        m = re.search(r':source:census(\d{4})$', ident)
        if m:
            add(ident, 'census', 'records', f'{m.group(1)} census, house by house', found, play=False)
    add(f'{slug}:records:census', 'returns', 'records', 'Census returns together', of('census'), play=False)
    add(f'{slug}:records:parish', 'parish', 'records', 'Catholic parish registers', of('register', 'baptism', 'marriage'))
    add(f'{slug}:records:civil', 'civil', 'records', 'Civil records', of('civil'))
    add(f'{slug}:place:1825', 'map', 'place', 'The 1825 map', [b for b in of('overlay', 'estate') if b.get('overlay')], play=False)
    add(f'{slug}:visual:photographs', 'photographs', 'visual', 'Photographs', of('photo'))
    present = [g for g in GROUPS if any(d['group'] == g[0] for d in out)]
    said = [g[2] for g in present]
    intro = ''
    if said:
        listed = said[0] if len(said) == 1 else ', '.join(said[:-1]) + ' and ' + said[-1]
        intro = f'Having explored the townland and its history, you can now discover more through {listed}.'
    return {'intro': intro, 'groups': [{'id': g[0], 'title': g[1]} for g in present], 'destinations': out}
