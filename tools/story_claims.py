"""Source-aware checks of the counts in story captions (docs/TOWNLAND_STORY_SPEC.md, section 4.5).

tools/build_story.py already checks that every number in a caption occurs in its evidence. That does not show the
number is used for the right thing. This module checks the quantity as well, only where the evidence is structured:

  census, closing   people and households, return by return, against the census events cited
  familycensus      households headed by each surname, and the heads named, against the event's `groups`
  householdindex    the number of households listed
  household         the number of people in the household
  valuation         plots, occupiers (the askaboutireland index) or transcription entries, whichever was counted

It reads nothing and writes nothing. Authored family captions are free prose, so nothing in them is judged by rule:
`review_flags` lists those that make census or valuation claims, with the held counts, for a person to read."""
import re

_WORDS = ('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen '
          'seventeen eighteen nineteen twenty').split()
# a four figure year is never read as a count, so "In 1901, five people" is a claim of five
_NUM = r'(?:(?!(?:1[6-9]|20)\d\d\b)\d+|' + '|'.join(_WORDS) + r')\b'
_LIST = r'\b(' + _NUM + r'(?:(?:, | and )' + _NUM + r')*)'
CENSUS_YEARS = ('1901', '1911', '1926')


def _value(token):
    token = token.lower()
    return int(token) if token.isdigit() else _WORDS.index(token)


def _values(text):
    return [_value(t) for t in re.findall(_NUM, text, re.I)]


def _claims(caption, noun):
    """[(values, matched text, span)] for each number, or list of numbers, written directly before `noun`."""
    return [(_values(m.group(1)), m.group(0), m.span()) for m in re.finditer(_LIST + r'\s+(?:' + noun + r')\b', caption, re.I)]


def _said(values):
    return ', '.join(str(v) for v in values)


def _unread(caption, spans):
    """Numbers in a caption that no recognised claim accounts for, years apart."""
    chars = list(caption)
    for a, z in spans:
        chars[a:z] = ' ' * (z - a)
    return [t for t in re.findall(r'\b\d+\b', ''.join(chars)) if not 1600 <= int(t) <= 2100]


def _census_totals(ev):
    m = re.match(r'(\d+) people in (\d+) households', ev.get('text', ''))
    return (int(m.group(1)), int(m.group(2))) if m else None


def _census(b, events):
    cap, out = b['caption'], []
    totals = [_census_totals(e) for e in events]
    if not totals or any(t is None for t in totals):
        expected = {'people': None, 'households': None}
    else:
        expected = {'people': [p for p, _ in totals], 'households': [h for _, h in totals]}
    for key, noun in (('people', 'people|person'), ('households', 'households?')):
        for values, text, _ in _claims(cap, noun):
            if values != expected[key]:
                held = _said(expected[key]) if expected[key] else 'no such count'
                out.append(f'{key} claim "{text}": the census evidence gives {held}')
    counts = b.get('counts')
    if counts and expected['people']:
        got = counts.get('returns') or [counts]
        for key in ('people', 'households'):
            if [r.get(key) for r in got] != expected[key]:
                out.append(f'{key} count carried by the beat ({_said([r.get(key) for r in got])}) differs from the '
                           f'census evidence ({_said(expected[key])})')
    return out


def _family_census(b, events):
    out, cap = [], b['caption']
    for ev in events:
        if ev.get('type') != 'family_census':
            continue
        groups, houses = ev.get('groups') or [], ev.get('households') or []
        heads = [f for _, forenames in groups for f in forenames]
        if houses:
            if len(houses) != len(heads):
                out.append(f'household claim: {len(heads)} households counted, {len(houses)} household lists held')
            for forename, house in zip(heads, houses):
                if not any(str(m.get('r', '')).lower().startswith('head') and str(m.get('f', '')).strip() == forename
                           for m in house):
                    out.append(f'household head claim: {forename or "(no forename)"} is not returned as head of the '
                               'household counted')
        if ev.get('unclear_heads') and 'headed by ' in cap:
            out.append('household head claim: a household returns more than one head, so none can be named')
        spans, said = [], set()
        for label, forenames in groups:
            for m in re.finditer(_LIST + r'\s+' + re.escape(label) + r'\s+households?(?!\w)', cap, re.I):
                spans.append(m.span())
                said.add(label)
                if _values(m.group(1)) != [len(forenames)]:
                    out.append(f'household claim "{m.group(0)}": {len(forenames)} households are headed by {label}')
        for label, _ in groups:
            if label not in said:
                out.append(f'household claim: the caption does not give the households headed by {label}')
        for noun, kind in (('people|person', 'people'), ('households?', 'household'), ('boarders?', 'boarder')):
            for _, text, span in _claims(cap, noun):
                if not any(a <= span[0] < z for a, z in spans):
                    out.append(f'{kind} claim "{text}": a family census event counts only households headed by the surname')
        if 'headed by ' in cap:
            named = [f for f in groups[0][1] if f] if len(groups) == 1 else []
            told = cap.split('headed by ', 1)[1]
            # compared as a whole phrase, because a forename may hold a full stop ("Samuel A. E")
            if not named or not re.match(re.escape(_phrase(named)) + r'(?:\.(?:\s|$)|$)', told):
                out.append(f'household head claim "headed by {told.rstrip(".")}": the heads returned are ' + (', '.join(named) or 'not listed'))
        for year in re.findall(r'\b(?:' + '|'.join(CENSUS_YEARS) + r')\b', cap):
            if year != ev['date']['label']:
                out.append(f'year claim {year}: the households are those of {ev["date"]["label"]}')
    return out


def _phrase(forenames):
    try:
        from tools import story_families as sf
    except ImportError:                  # run as a script from tools/
        import story_families as sf
    return sf._heads_phrase(forenames)


def _households(b, events):
    out = []
    if b['kind'] == 'householdindex':
        n = len([e for e in events if e.get('type') == 'household'])
        for values, text, _ in _claims(b['caption'], 'households?'):
            if values != [n]:
                out.append(f'household claim "{text}": {n} households are listed')
        for _, text, _ in _claims(b['caption'], 'people|person'):
            out.append(f'people claim "{text}": the household list counts households')
    else:
        for ev in events:
            if ev.get('type') != 'household':
                continue
            for m in re.finditer(r'household of (' + _NUM + r')', b['caption'], re.I):
                if _value(m.group(1)) != len(ev['members']):
                    out.append(f'people claim "{m.group(0)}": the household has {len(ev["members"])} people')
            for _, text, _ in _claims(b['caption'], 'households?'):
                out.append(f'household claim "{text}": the beat is about one household')
    return out


# what a valuation event counted (tools/events.py, valuation_event), and the noun a caption may use for it
_VALUATION = (('plots are numbered', 'plots?', 'plots on the printed page'),
              ('occupiers are named', 'occupiers?', 'occupiers in the askaboutireland index'),
              ('entries name an occupier', 'entries|entry', 'transcription entries naming an occupier'))
_VALUATION_NOUNS = ('plots?', 'occupiers?', 'entries|entry', 'holdings?', 'households?', 'people|person')


def _valuation(b, events):
    out = []
    for ev in events:
        if ev.get('type') != 'valuation':
            continue
        for phrase, noun, meaning in _VALUATION:
            m = re.search(r'(\d+) ' + phrase, ev.get('text', ''))
            if not m:
                continue
            count = int(m.group(1))
            for other in _VALUATION_NOUNS:
                for values, text, _ in _claims(b['caption'], other):
                    if other != noun or values != [count]:
                        out.append(f'valuation claim "{text}": the count held is {count} {meaning}')
    return out


def claim_problems(b, by_id):
    """Counts in one beat that contradict its structured evidence. Empty means none was found."""
    events = [by_id[i] for i in (b.get('evidence') or {}).get('events', []) if i in by_id]
    kind = b.get('kind')
    if kind in ('census', 'closing'):
        return _census(b, [e for e in events if e.get('type') == 'census'])
    if kind == 'familycensus':
        return _family_census(b, events)
    if kind in ('householdindex', 'household'):
        return _households(b, events)
    if kind == 'valuation':
        return _valuation(b, events)
    return []


def review_flags(doc, threads, by_id):
    """Lines for a person to read: claims no rule here can judge. Nothing in this list fails a build."""
    authored = {t['id']: t for t in threads if t.get('caption') and not t.get('auto')}
    out = []
    for b in (b for c in doc['chapters'] for b in c['beats']):
        cap = b['caption']
        if b['kind'] in ('census', 'closing'):
            for i in b['evidence']['events']:
                ev = by_id.get(i, {})
                totals, sizes = _census_totals(ev), ev.get('household_sizes')
                if totals and sizes and (sum(sizes), len(sizes)) != totals:
                    out.append(f'{b["id"]}: {i} says {totals[0]} people in {totals[1]} households, its household list '
                               f'holds {sum(sizes)} in {len(sizes)}')
            spans = [s for noun in ('people|person', 'households?') for _, _, s in _claims(cap, noun)]
            loose = _unread(cap, spans)
            if loose and any(by_id.get(i, {}).get('type') == 'census' for i in b['evidence']['events']):
                out.append(f'{b["id"]}: number with no recognised census quantity: {", ".join(loose)}')
        if b['kind'] == 'familycensus':
            for i in b['evidence']['events']:
                homes = by_id.get(i, {}).get('households') or []
                if len({repr(h) for h in homes}) < len(homes):
                    out.append(f'{b["id"]}: two households with identical members, check the return forms')
                n = by_id.get(i, {}).get('unclear_heads')
                if n:
                    out.append(f'{b["id"]}: {n} household{"" if n == 1 else "s"} with more than one returned head, '
                               'no head named')
        if b['kind'] != 'family':
            continue
        t = next((authored[i] for i in b['evidence']['events'] if i in authored), None)
        if t is None:
            continue
        years = [y for y in CENSUS_YEARS if re.search(r'\b' + y + r'\b', cap) or y in t.get('covers', [])]
        for y in years:
            held = '; '.join(f'{f}: {c["people"]} people, {c["households_headed"]} households headed, in '
                             f'{c["households_with"]} households, {c["boarders"]} boarders'
                             for f, c in t.get('census_facts', {}).get(y, {}).items()) or 'no return held'
            state = 'declared as covered' if y in t.get('covers', []) else 'not declared, generated beat kept where one exists'
            out.append(f'{b["id"]}: authored caption and the {y} census ({state}). Held: {held}')
        found = [text for noun in ('plots?', 'occupiers?') for _, text, _ in _claims(cap, noun)]
        if found:
            out.append(f'{b["id"]}: authored count to check against its own source: {", ".join(found)}')
    return out
