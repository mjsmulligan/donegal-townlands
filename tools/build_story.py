"""Build a townland's story beats (docs/TOWNLAND_STORY_SPEC.md).
Usage:
    python tools/build_story.py cullionboy
    python tools/build_story.py --all     only cases that have a story; also writes the survey report

Reads the case's records through tools/events.py (Griffith's, census and baptism events,
media) and place.json, and writes townlands/<name>/records/story.json. Nothing else is written.
The file is generated and never edited by hand.

A beat is one moment in the story: a kind, a time, a place and camera level, a card to open, a
caption, the evidence behind it and how certain it is. Captions are rule based and deterministic:
the same records give the same file. They follow docs/TOWNLAND_STORY_SPEC.md (third person, plain words,
evidence only) with one softening agreed 2026-11-20: a link that is possible but not certain may
carry the single word "possibly". The generator checks every beat before writing and stops if one
fails, naming the beat.
"""
import csv, datetime, hashlib, json, pathlib, re, shutil, sys
from urllib.parse import quote

try:
    from tools import events as bt, story_families as sf, credits, civil_story as cs, story_destinations as sd
    from tools import story_claims as sc, caption_quality as cq
except ImportError:                  # run as a script: python tools/build_story.py
    import events as bt, story_families as sf, credits
    import civil_story as cs, story_destinations as sd
    import story_claims as sc, caption_quality as cq

ROOT = bt.ROOT
SCHEMA = 1
BAPTISM_MIN_AGE = bt.BAPTISM_MIN_AGE
MARRIAGE_MIN_AGE = bt.MARRIAGE_MIN_AGE
KIND_ORDER = {'title': 0, 'estate': 1, 'valuation': 1, 'familyhead': 1, 'familyvaluation': 2, 'family': 2, 'baptism': 2, 'marriage': 2, 'familycivil': 2, 'civil': 2, 'register': 2, 'census': 3, 'familycensus': 3, 'householdindex': 3, 'household': 4, 'photo': 5, 'closing': 9}
CERTAINTY = ('stated', 'possible')
CAMERAS = ('parish', 'townland', 'household')

# The cover of the Tawnawilly parish register, one image for the whole parish. It belongs to the parish, not to
# any townland: it has one place in the media library, docs/media/parishes/tawnawilly/, and every register beat
# points at it (docs/MEDIA_SPEC.md sections 4 and 5). The original is in data/source/nli_parish/tawnawilly/images/.
COVER_FILE = 'parishes/tawnawilly/register-cover.jpg'
COVER_MEDIA = {
    'url': 'media/parishes/tawnawilly/register-cover.jpg',
    'caption': 'The cover of the Tawnawilly parish register, Diocese of Raphoe. Baptisms run from 18 December 1872 '
               'to 30 December 1880 and marriages from 9 January 1873 to 2 October 1880.',
    'alt': 'The handwritten label on the cover of the parish register: Diocese of Raphoe, Parish Tawnawilly, '
           'baptisms December 18 1872 to December 30 1880, marriages January 9 1873 to October 2 1880',
    'source': 'National Library of Ireland, Catholic Parish Registers, microfilm 04599/04',
    'credit': 'nli', 'reference': 'NLI microfilm 04599/04, cover',
}
STAGES = ('map',)                 # the only scene stage: the story is drawn over the map
REQUIRED = ('id', 'kind', 'chapter', 'time', 'place', 'scene', 'caption', 'evidence', 'duration_ms')
WORDS_PER_SECOND = 2.5
MIN_MS, MAX_MS, PHOTO_MS = 4000, 14000, 1000

# Built from code points so this file holds no em dash or en dash character.
DASHES = (chr(0x2014), chr(0x2013))
SOURCE_TALK = ('the records show', 'is recorded as', 'are recorded as', 'was recorded as', 'were recorded as',
               'according to', 'the census taker', 'the register records', 'on the register')
HEDGES = ('probably', 'perhaps', 'maybe', 'presumably', 'likely', 'it seems', 'seems to', 'tempting to think',
          'one imagines', 'must have')

ONES = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve',
        'thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen', 'twenty']
TENS = {'twenty': 20, 'thirty': 30, 'forty': 40, 'fifty': 50, 'sixty': 60, 'seventy': 70, 'eighty': 80, 'ninety': 90}
WORD_VALUE = {w: i for i, w in enumerate(ONES)}
MONTH_ORDER = {n: i + 1 for i, n in enumerate(bt.MONTH_NAMES)}


# ---------------------------------------------------------------- wording

def pick(beat_id, count):
    """A stable choice among `count` wordings, so a rebuild never changes a caption."""
    return int(hashlib.sha1(beat_id.encode('utf-8')).hexdigest(), 16) % count


def num(n):
    """Words up to twenty and figures above (docs/TOWNLAND_STORY_SPEC.md, Captions)."""
    return ONES[n] if 0 <= n <= 20 else str(n)


def plural(n, one, many):
    return f'{num(n)} {one if n == 1 else many}'


def capital(text):
    return text[:1].upper() + text[1:]


def numbers_in(text):
    """Every number a caption mentions, written as a figure or as a word."""
    found = {int(m) for m in re.findall(r'\d+', text)}
    low = text.lower()
    for tens, value in TENS.items():
        for m in re.finditer(r'\b' + tens + r'(?:-(one|two|three|four|five|six|seven|eight|nine))?\b', low):
            found.add(value + (WORD_VALUE[m.group(1)] if m.group(1) else 0))
    for word, value in WORD_VALUE.items():
        if value and re.search(r'\b' + word + r'\b', low):
            found.add(value)
    return found


def duration_ms(caption, has_media):
    words = len(caption.split())
    ms = int(round(words / WORDS_PER_SECOND * 1000))
    ms = max(MIN_MS, min(MAX_MS, ms))
    return ms + (PHOTO_MS if has_media else 0)


# ---------------------------------------------------------------- beats

def year_of(event):
    return int(event['sort'][:4])


def span_label(event):
    """A year, or a decade phrased for a sentence ("the 1850s")."""
    label = event['date']['label']
    if label.startswith('The '):
        return label.lower()
    return label.split()[-1] if event['date']['kind'] == 'exact' else label


def beat(kind, key, chapter, event_ref, caption, place, certainty='stated', basis='', events=(), media=(), camera='townland', counts=None):
    """event_ref: the event (or events) whose date places the beat. `events` are the evidence ids."""
    first = event_ref[0] if isinstance(event_ref, (list, tuple)) else event_ref
    last = event_ref[-1] if isinstance(event_ref, (list, tuple)) else event_ref
    bid = f"{place['townland']}:beat:{kind}:{key}"
    when = last if kind == 'closing' else first
    time = {'label': when['date']['label'], 'iso': when['date']['iso'], 'sort': when['sort'],
            'approximate': bool(when.get('approximate_sort'))}
    card = events[0] if events else ''
    out = {
        'id': bid, 'kind': kind, 'chapter': chapter, 'time': time,
        'place': dict(place, camera=camera),
        'scene': {'stage': 'map', 'open_card': card},
        'caption': caption,
        'people': [], 'media': list(media),
        'evidence': {'events': list(events), 'basis': basis, 'certainty': certainty},
        'duration_ms': duration_ms(caption, bool(media)),
        'audio': None,
    }
    if counts:
        out['counts'] = counts
    return out


def vr_key(spelling):
    return sf.vr.key(spelling)


def name_list(labels):
    labels = [x for x in labels if x]
    return labels[0] if len(labels) == 1 else ', '.join(labels[:-1]) + ' and ' + labels[-1] if labels else ''


def place_names(record):
    """The civil parish and barony of a case, from the hand kept place_names.csv, by the ids on its place record."""
    path = ROOT / 'data' / 'processed' / 'places' / 'place_names.csv'
    if not path.is_file():
        return '', ''
    import csv
    with open(path, encoding='utf-8-sig', newline='') as h:
        by_id = {r['logainm_id']: r['name_en'] for r in csv.DictReader(h)}
    return by_id.get(str(record.get('civil_parish_id', '')), ''), by_id.get(str(record.get('barony_id', '')), '')


def widen_span(a, z, years):
    """The first and last labels of a story, widened to the years of the civil records told in it: a marriage of 1870 in
    a townland whose other records begin in 1901 moves the start of the story to 1870."""
    if not years:
        return a, z
    if not a and not z:          # the civil records are all that is held
        return str(years[0]), str(years[-1])
    year = lambda label: int(m.group()) if (m := re.search(r'\d{4}', label or '')) else None
    ya, yz = year(a), year(z)
    if ya is not None and years[0] < ya:
        a = str(years[0])
    if yz is not None and years[-1] > yz:
        z = str(years[-1])
    return a, z


def also_found(spellings):
    """The sentence naming the other spellings a place or a family is recorded under; empty when there are none."""
    return f' Also found in records under {name_list(spellings)}.' if spellings else ''


def _csv_rows(path):
    import csv
    if not path.is_file():
        return []
    with open(path, encoding='utf-8-sig', newline='') as h:
        return list(csv.DictReader(h))


def townland_spellings(logainm_id, display):
    """The other spellings of a townland's name found in records: the agreed aliases (place_aliases.csv) and the
    census spellings the user accepted. A parish written after the name, a ditto mark and "(part of)" are not part of
    the name, and an entry cut down to initials is not shown."""
    lid = str(logainm_id)
    found = [r['alias'] for r in _csv_rows(ROOT / 'data' / 'reference' / 'place_aliases.csv') if r['logainm_id'] == lid]
    found += [r['census_spelling'] for r in _csv_rows(ROOT / 'data' / 'processed' / 'places' / 'census_spelling_review.csv')
              if r['accepted_logainm_id'] == lid and r['status'].startswith('accepted')]
    letters = lambda s: re.sub(r'[^a-z]', '', s.casefold())
    seen, out = {letters(display)}, []
    for s in found:
        s = re.sub(r'\s*\(part of\)|\s+(Tawnawilly|Killymard|Donegal|Do)$', '', s.strip())
        if '.' in s or ',' in s or any(len(w) == 1 for w in s.split()) or letters(s) in seen:
            continue
        seen.add(letters(s))
        out.append(s)
    return sorted(out, key=str.casefold)


def family_spellings(thread, written):
    """The spellings of a family's surname, other than its own label, that this townland's records use. `written`
    is every surname as the records hold it; only those the family's thread already stands for are named, so
    nothing is grouped here that the surname dictionary does not group."""
    seen = {vr_key(x) for label in thread.get('labels', [thread['label']]) for x in re.split(r'[()]', label)}
    ours, shown = set(thread.get('spellings', ())), {}
    for s in written:
        s = str(s).strip()
        k = vr_key(s)
        if k in ours and k not in seen and (k not in shown or shown[k].isupper()):
            shown[k] = s
    return sorted((re.sub(r'\bMc([a-z])', lambda m: 'Mc' + m.group(1).upper(), s.title()) if s.isupper() else s
                   for s in shown.values()), key=str.casefold)


def title_beat(display, name_ga, events, place, header, end_label='', families=0, parish='', barony='', start_label='', span_ids=(), also=()):
    held = bool(events or start_label)        # civil records alone give the story its years
    if held:
        a, b = start_label or span_label(events[0]), end_label or span_label(events[-1])
        runs = f'Its story here runs from {a} to {b}.' if a != b else f'Its story here is {a}.'
    else:
        runs = ''
    irish = f', in Irish {name_ga}' if name_ga else ''
    where = ''
    if parish and barony:
        where = f', in the civil parish of {parish} and the barony of {barony}'
    elif parish:
        where = f', in the civil parish of {parish}'
    if held and families > 1:
        a, b = start_label or span_label(events[0]), end_label or span_label(events[-1])
        tail = f'from {a} to {b}.' if a != b else f'in {a}.'
        caption = f'{display}{irish}{where}. Here is the story of {display} and its {num(families)} families, {tail}'
    else:
        caption = (f'{display}{irish}{where}. {runs}').strip() if runs else f'This is {display}{irish}{where}.'
    caption += also_found(list(also))
    first = events[0] if events else {'date': {'label': '', 'iso': ''}, 'sort': '0000-01-01'}
    ids = ([events[0]['id'], events[-1]['id']] if events else []) + list(span_ids)
    b = beat('title', 'title', f"{place['townland']}:ch:intro", first, caption, place,
             basis='place_record', events=ids, media=[r['file'] for r in header], camera='parish')
    b['scene']['open_card'] = ''
    b['time'] = {'label': '', 'iso': '', 'sort': first['sort'], 'approximate': True}
    return b


def estate_beat(ev, place, names=()):
    y = ev['date']['label']
    town = place['name']
    h, t = ev['estate']['holdings'], ev['estate']['tenants']
    if y == '1825':
        lead = f"In {y} a map of the Arran estate laid out {town} in {plural(h, 'holding', 'holdings')}."
    else:
        lead = f"In {y} the Arran estate rental listed {town}."
    cap = f"{lead} In all, {num(t)} tenants were named." if t != 1 else f"{lead} One tenant was named."
    if names:
        cap += f' They included {name_list(names)}.'
    out = beat('estate', y, f"{place['townland']}:ch:{y}", ev, cap, place,
               basis=ev['association']['basis'], events=[ev['id']], counts={'holdings': h, 'tenants': t})
    # the transcription of the sheet or rental page, names and rents as written (NLI images are not reproduced)
    out['transcript'] = estate_transcript(ev)
    return out


def overlay_beat(ev, place, ov):
    """The 1825 map laid over the townland's modern outline: the user's outline sketch of the Lough map, fitted to the
    boundary (tools/lough_overlay.py). It is a moment of its own with no panel, so the map is the picture. The caption
    says it is a sketch and an approximate fit; the fit figures stay in overlay.json."""
    town = place['name']
    cap = f"The 1825 map of {town}, sketched over today's boundary. The fit is approximate."
    out = beat('estate', ov['year'] + '-map', f"{place['townland']}:ch:{ov['year']}", ev, cap, place,
               basis=ev['association']['basis'], events=[ev['id']])
    b = ov['bounds']
    out['overlay'] = {'file': ov['file'], 'bounds': [[b['south'], b['west']], [b['north'], b['east']]], 'credit': ov['credit']}
    return out


def load_overlay(slug):
    path = bt.build.case_dir(slug, ROOT) / 'overlay' / 'overlay.json'
    if not path.is_file():
        return None
    ov = json.loads(path.read_text(encoding='utf-8'))
    return ov if (path.parent / ov['file']).is_file() else None


def load_shading(slug):
    """For each family on the page that the researcher's 1825 plot sheet names: the outlines of its plots on the 1825 map
    (overlay/plots.json from tools/lough_overlay.py, mapped by overlay/family_plots.json). {family label: [[[lat, lng]...]...]}.
    A plot with no outline (the map has none for it) is left out. Shown on the family's own beat, never on the general map beat."""
    base = bt.build.case_dir(slug, ROOT) / 'overlay'
    sheet = ROOT / 'data' / 'source' / 'estate_records' / 'arran_donegal' / 'raw' / f'lough_1825_{slug}_plots_user_sheet.csv'
    if not all(f.is_file() for f in (base / 'plots.json', base / 'family_plots.json', sheet)):
        return {}
    plots = json.loads((base / 'plots.json').read_text(encoding='utf-8'))['plots']
    fam = json.loads((base / 'family_plots.json').read_text(encoding='utf-8'))['families']
    with open(sheet, encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    out = {}
    for label, names in fam.items():
        nums = [r['plot_no'] for r in rows if r['holder_family_in_user_sheet'] in names]
        out[label] = [plots[n] for n in nums if n in plots]
    return out


def estate_transcript(ev):
    es = ev['estate']
    y = ev['date']['label']
    if y == '1825':
        title, refhead = 'Reference sheet to the map, 1825', 'Holding'
        credit = 'Transcribed from the reference page to James Lough\'s map of Drimmeenan (Druminnin), 1825. National Library of Ireland, MS L 441/14.'
    else:
        title, refhead = f'Rental of the estate, year ending November {y}', 'Line'
        credit = 'Transcribed from the Arran estate rental, 1831.'
    rows = [{'ref': r['ref'], 'name': r['name'], 'rent': r['rent'], 'note': r['note']} for r in es.get('rows', [])]
    return {'title': title, 'refhead': refhead, 'renthead': 'Yearly rent' if any(r['rent'] for r in rows) else '',
            'rows': rows, 'credit': credit}


def family_beat(ev, place):
    key = ev['id'].rsplit(':', 1)[1]
    return beat('family', key, f"{place['townland']}:ch:families", ev, ev['text'], place, certainty='stated',
                basis=ev['association']['basis'], events=[ev['id']])


def valuation_beat(ev, place, media=(), names=()):
    town = place['name']
    parts = ev['text'].split('. ', 1)
    tail = re.sub(r'\s*\([^)]*\)', '', parts[1]).rstrip('.').replace('the townland', town) if len(parts) == 2 else ''
    patterns = [f"In the 1850s the land was valued and its occupiers listed. In all, {tail}.",
                f"Griffith's Valuation listed the land and its occupiers in the 1850s. Here, {tail}."]
    cap = patterns[pick(ev['id'], len(patterns))] if tail else "In the 1850s the land was valued and its occupiers listed."
    if names:
        cap += f' The occupiers included {name_list(names)}.'
    b = beat('valuation', 'griffiths', f"{place['townland']}:ch:1850s", ev, cap, place,
             basis=ev['association']['basis'], events=[ev['id']], media=media)
    if ev.get('griffiths_rows'):
        g = ev['griffiths_rows']       # the occupiers' names; with a page image too, the player shows one after the other
        b['transcript'] = {'title': f"Griffith's Valuation, {town}", 'refhead': g['refhead'], 'renthead': 'Valuation' if any(r.get('value') for r in g['rows']) else '',
                           'rows': [{'ref': r['ref'], 'name': r['name'], 'rent': r.get('value', ''), 'note': ''} for r in g['rows']],
                           'credit': g['credit']}
    return b


def reads_as(point):
    """One open detail of a disputed entry, as a sentence: 'The day reads as 13 or 15.'"""
    end = '' if point['b'].endswith('.') else '.'       # an abbreviation such as Laur. already ends the sentence
    return f"The {point['what']} reads as {point['a']} or {point['b']}{end}"


def uncertain_sentences(e, subject=''):
    """What a disputed entry leaves open, named (DECISIONS.md, 2026-12-12). At most three details are named; the
    rest are in the records behind the beat. With a subject ('For Patrick, ') the first sentence is led by it."""
    points = e.get('uncertain') or []
    parts = [reads_as(p) for p in points[:3]]
    if len(points) > 3:
        parts.append('Other details are also read differently.')
    if subject and parts:
        parts[0] = subject + parts[0][0].lower() + parts[0][1:]
    return ' '.join(parts)


def unclear_sentence(e, subject=''):
    """What a single reader marked doubtful in a baptism, named: 'The page is unclear on the date and the mother's
    name.' With a subject ('For Patrick, ') the sentence is led by it."""
    words = e.get('unclear') or []
    if not words:
        return ''
    what = words[0] if len(words) == 1 else ', '.join(words[:-1]) + ' and ' + words[-1]
    if subject:
        return f'{subject}the page is unclear on the {what}.'
    return f'The page is unclear on the {what}.'


def enough_for_story(events):
    """A case has a story with two events, or with one parish register event (a baptism or a marriage) or one
    civil record, however short (the user, 2026-12-12 and 2026-12-22). Anything less has a title card and a note."""
    return len(events) >= 2 or any(e.get('type') in ('baptism', 'marriage', 'civil', 'civilsummary') for e in events)


def baptised_when(date):
    """'on 13 October 1873', or 'in August 1875' where the register gives only the month."""
    return ('in ' if date.get('kind') == 'month' else 'on ') + date['label']


def child_name(e):
    return e['title'][len('Baptism of '):] if e['title'].startswith('Baptism of ') else e['title']


def baptism_panel(group):
    """The transcription panel of the baptisms a beat tells: the entry and its image for one, and for several a list
    of the children, each opening its own entry. None where no image is held."""
    if len(group) == 1:
        return register_transcript(group[0])
    rows = []
    for e in group:
        row = {'ref': e['date']['label'].rsplit(' ', 1)[0], 'name': child_name(e), 'rent': '', 'note': ''}
        if record := register_transcript(e):
            row['record'] = record
        rows.append(row)
    if not any('record' in r for r in rows):
        return None
    return {'title': 'Baptism register entries', 'refhead': 'Date', 'renthead': '', 'rows': rows,
            'credit': f"Tap a name to see the entry. {group[0]['register'].capitalize()} parish register."}


def baptism_beats(events, place, media=()):
    out = []
    by_year = {}
    for ev in events:
        by_year.setdefault(year_of(ev), []).append(ev)
    town = place['name']
    for year in sorted(by_year):
        group = by_year[year]
        ids = [e['id'] for e in group]
        doubtful = [e for e in group if e['association']['basis'] == 'page_place_doubtful']
        cert = 'possible' if doubtful else 'stated'
        chapter = f"{place['townland']}:ch:baptisms"
        if len(group) == 1:
            e = group[0]
            child = child_name(e)
            father = next((p['name'] for p in e['people'] if p['role'] == 'father'), '')
            mother = next((p['name'] for p in e['people'] if p['role'] == 'mother'), '')
            parents = ' and '.join(x for x in (father, mother) if x)
            cap = f"{child} was baptised {baptised_when(e['date'])}."
            if parents:
                cap += f" {parents} were the parents." if father and mother else f" {parents} was the parent."
            if e.get('uncertain'):
                cap += ' ' + uncertain_sentences(e)
            if e.get('unclear'):
                cap += ' ' + unclear_sentence(e)
            if doubtful:
                cap += f' The family was possibly from {town}.'
            entry = baptism_panel(group)
            out.append(beat('baptism', e['sort'] + '-' + e['id'].split(':')[-1], chapter, e, cap, place,
                            media=() if entry else media, certainty=cert, basis=e['association']['basis'], events=ids))
            if entry:
                out[-1]['transcript'] = entry
        else:
            shown = group[:4]
            bits = []
            for e in shown:
                child = e['title'][len('Baptism of '):] if e['title'].startswith('Baptism of ') else e['title']
                day = e['date']['label'].rsplit(' ', 1)[0]      # the year is named once, in the sentence
                bits.append(f"{child} {'in' if e['date'].get('kind') == 'month' else 'on'} {day}")
            more = len(group) - len(shown)
            listed = ', '.join(bits[:-1]) + ' and ' + bits[-1] if len(bits) > 1 else bits[0]
            if more:
                listed += f', and {num(more)} more'
            cap = f'{capital(num(len(group)))} children were baptised in {year}: {listed}.'
            for e in group:
                if e.get('uncertain'):
                    who = e['title'][len('Baptism of '):] if e['title'].startswith('Baptism of ') else e['title']
                    cap += ' ' + uncertain_sentences(e, f"For {who.split()[0]}, ")
                if e.get('unclear'):
                    who = e['title'][len('Baptism of '):] if e['title'].startswith('Baptism of ') else e['title']
                    cap += ' ' + unclear_sentence(e, f"For {who.split()[0]}, ")
            if doubtful:
                names = [e['title'][len('Baptism of '):] if e['title'].startswith('Baptism of ') else e['title']
                         for e in doubtful]
                who = ' and '.join(names) if len(names) < 3 else ', '.join(names[:-1]) + ' and ' + names[-1]
                cap += f' {who} {"was" if len(names) == 1 else "were"} possibly from {town}.'
            entry = baptism_panel(group)
            out.append(beat('baptism', f'{year}', chapter, group[0], cap, place, certainty=cert,
                            media=() if entry else media, basis=group[0]['association']['basis'], events=ids))
            if entry:
                out[-1]['transcript'] = entry
    return out


def lived_sentence(e, town):
    """Who lived at the townland, from the residences of the entry that placed the marriage. 'Both lived at X.',
    'He lived at X.', 'The bride's parents lived at X.' With a doubtful place the verb is 'possibly lived'."""
    via = e.get('via') or []
    possibly = 'possibly ' if e['association']['basis'] == 'page_place_doubtful' else ''
    own = [s for s in ('groom', 'bride') if s in via]
    parents = [s for s in ('groom', 'bride') if s not in via and s + '_parents' in via]
    out = []
    if own:
        who = 'Both' if len(own) == 2 else ('He' if own[0] == 'groom' else 'She')
        out.append(f'{who} {possibly}lived at {town}.')
    if parents:
        who = 'Both sets of parents' if len(parents) == 2 else f"The {parents[0]}'s parents"
        out.append(f'{who} {possibly}lived at {town}.')
    return ' '.join(out)


def register_entry_image(e):
    """The image of one parish register entry, where it is held in the media library
    (sources/<register>-register/<baptism|marriage>-<row_id>.jpg), in the form the transcription panel shows; else
    None."""
    register, ref, kind = e.get('register'), (e.get('source') or {}).get('reference'), e.get('type', 'marriage')
    if not register or not ref:
        return None
    file = f"sources/{register}-register/{kind}-{ref.lower()}.jpg"
    if not (ROOT / 'docs' / 'media' / file).is_file():
        return None
    name, _, page = e['source']['label'].rpartition(', page ')
    where = f"{register.capitalize()} parish register, page {page}. " if name else ''
    return {'file': file, 'alt': f'The {kind} entry in the parish register',
            'note': 'Tap the image to enlarge it.',
            'credit': where + credits.CREDITS['nli']['image_line'], 'more': True}


def _split(value):
    return [x.strip() for x in value.split(';') if x.strip()]


def _prefixed(part):
    """('W', 'a; b') for a part written 'W: a; b', else ('', part)."""
    m = re.match(r'(B|F|M|S|R|PR|Par|Imp|W|WR|Banns|Rem):\s*(.*)$', part)
    return (m.group(1), m.group(2)) if m else ('', part)


def marriage_fields(parts):
    """'date | groom x bride | ... | priest'. Both registers keep witnesses as 'W: a; b'; the Drumhome entries also
    give residences, parents and notes, each under its own prefix."""
    fields = [('Married', parts[0])]
    pairs = {'R': ('Groom of', 'Bride of'), 'Par': ("Groom's parents", "Bride's parents"),
             'PR': ("Groom's parents of", "Bride's parents of")}
    for part in parts[1:]:
        tag, value = _prefixed(part)
        if tag == 'W':
            fields += [('Witness', w) for w in _split(value)]
        elif tag == 'WR':
            fields += [('Witnesses of', value)]
        elif tag in pairs:
            fields += list(zip(pairs[tag], _split(value)))
        elif tag:
            fields.append(('Note', value))
        elif ' x ' in part:
            fields += list(zip(('Groom', 'Bride'), (n.strip() for n in part.split(' x ', 1))))
        elif part:
            fields.append(('Priest', part))
    return fields


def baptism_fields(parts):
    """'date | child | F: name | M: name | townland | S: a; b | priest', as the register's verbatim reading is kept.
    The Drumhome entries add the birth date ('B:') and sometimes a remark."""
    fields = [('Baptised', parts[0]), ('Child', parts[1])]
    sponsors = False
    for part in parts[2:]:
        tag, value = _prefixed(part)
        if tag == 'S':
            sponsors = True
            fields += [('Sponsor', x) for x in _split(value)]
        elif tag:
            fields.append(({'B': 'Born', 'F': 'Father', 'M': 'Mother', 'Rem': 'Note'}.get(tag, 'Note'), value))
        elif part:
            fields.append(('Priest' if sponsors else 'Townland', part))
    return fields


def register_transcript(e, need_image=True):
    """The panel of one parish register entry: the entry as transcribed, with its image as the second page. None
    where no image is held, unless `need_image` is off (the register list shows every entry)."""
    image = register_entry_image(e)
    if not image and need_image:
        return None
    kind = e.get('type', 'marriage')
    parts = [p.strip() for p in e['recorded'].split('|')]
    fields = (baptism_fields if kind == 'baptism' else marriage_fields)(parts)
    return {'title': f'{kind.capitalize()} register entry', 'refhead': 'Entry', 'renthead': '',
            'rows': [{'ref': a, 'name': b, 'rent': '', 'note': ''} for a, b in fields if b],
            'credit': 'Transcribed from the image of the register; spellings are as read.',
            **({'images': [image]} if image else {})}


def marriage_beats(events, place, media=(), chapter=None, evidence=None):
    """One beat for each register marriage placed at the townland. Told as stated unless every residence that placed
    it was marked doubtful, when it is told with 'possibly'. What the reader marked unclear is named."""
    out = []
    town = place['name']
    for e in events:
        groom = next(p['name'] for p in e['people'] if p['role'] == 'groom')
        bride = next(p['name'] for p in e['people'] if p['role'] == 'bride')
        doubt = e['association']['basis'] in ('page_place_doubtful', 'linked_record_doubtful')
        ids = [e['id']]
        if e.get('linked') and e['linked'][0]['source'] != 'civil_marriage':          # the townland comes from a child's record: say so, with that record's date
            link = e['linked'][0]
            kind, verb = {'child_baptism': ('baptism', 'baptised'), 'child_birth': ('civil', 'born')}[link['source']]
            child = (evidence or {})[link['evidence_row_id']]
            ids.append(child['id'])
            cap = (f"{groom} and {bride} were married {baptised_when(e['date'])}. They were {'possibly ' if doubt else ''}living at {town} "
                   f"when a child was {verb} {baptised_when(child['date'])}.")
        else:
            cap = f"{groom} and {bride} were married {baptised_when(e['date'])}. {lived_sentence(e, town)}"
        if e.get('unclear'):
            cap += ' ' + unclear_sentence(e)
        entry = register_transcript(e)
        b = beat('marriage', e['sort'] + '-' + e['id'].split(':')[-1],
                 chapter or f"{place['townland']}:ch:marriages", e, cap, place, media=() if entry else media,
                 certainty='possible' if doubt else 'stated', basis=e['association']['basis'],
                 events=ids)
        if entry:
            b['transcript'] = entry
        out.append(b)
    return out


def marriage_composite(b, e, town):
    """One card for a marriage held in both the civil and the parish register: the civil beat, with the parish
    entry set beside it, without witnesses."""
    who = {r['party'] for r in e['linked']}
    lived = {('bride',): 'She', ('groom',): 'He'}.get(tuple(sorted(who)), 'Both')
    cap = f"{b['caption'].rstrip('.')}, entered in both the civil and parish registers. {lived} lived at {town}."
    b['caption'], b['duration_ms'] = cap, duration_ms(cap, False)
    b['evidence']['events'] = b['evidence']['events'] + [e['id']]
    line = lambda ref, name: {'ref': ref, 'name': name, 'rent': '', 'note': ''}
    head = lambda name: dict(line('', name), group=True)
    t = b['transcript']
    rows = [r for r in t['rows'] if r['ref'] != 'Witnesses']       # witnesses are left off the shared card
    if not any(r.get('group') for r in rows):
        rows = [head(t['title'])] + rows
    people = {role: [p['name'] for p in e['people'] if p['role'] == role] for role in ('groom', 'bride')}
    t['rows'] = rows + [head('Parish register, ' + e['date']['label']), line('Married', e['date']['label']),
                        line('Groom', people['groom'][0]), line('Bride', people['bride'][0])]
    t['title'] = 'Marriage records'
    if image := register_entry_image(e):
        t['images'] = t.get('images', []) + [image]
    t['credit'] += ' The parish entry is from the ' + bt.REGISTERS[e['register']]['label'] + '.'


def civil_beats(thread, place):
    """One family's births, marriages and deaths in the townland, told in the family's own thread (WP24). Each event
    is a beat at its own date. Only children born on one day to the same parents are one beat. An event with a
    specific unresolved question about its place (an unverified spelling, or an open research question) is told with
    "possibly", once in the beat. The level of certainty is never mixed within a beat."""
    town, slug, n = place['name'], place['townland'], thread['id'].rsplit(':', 1)[1]
    cert_word = lambda doubt: 'possible' if doubt else 'stated'
    groups = {}
    for e in sorted(thread.get('civil', []), key=lambda e: (e['sort'], e['id'])):
        c = e['civil']
        key = (e['sort'], c['kind'], c['doubt'], (c['father'], c['mother'])) if c['kind'] == 'birth' else (e['sort'], c['kind'], c['doubt'], c['row_id'])
        groups.setdefault(key, []).append(e)
    out = []
    for key, group in groups.items():
        first = group[0]
        c0 = first['civil']
        kind, doubt, ids = c0['kind'], c0['doubt'], [e['id'] for e in group]
        # a marriage whose groom and bride sit in the same family thread arrives as two events of one row: one beat
        one = len({e['civil']['row_id'] for e in group}) == 1
        if one:
            cap = first['text']
        else:
            names = [e['civil']['forename'] or e['civil']['subject'] for e in group]
            cap = f"{', '.join(names[:-1])} and {names[-1]} were born on {c0['date_label']}."
            if c0['father'] and c0['mother']:
                cap += f" {c0['father']} and {c0['mother']} were the parents."
            elif c0['father'] or c0['mother']:
                cap += f" {c0['father'] or c0['mother']} was the {'father' if c0['father'] else 'mother'}."
        if doubt:
            who1 = c0['forename'] or c0['subject']
            cap += {'birth': f' The birth was possibly at {town}.' if one else f' The births were possibly at {town}.',
                    'death': f' The death was possibly at {town}.',
                    'marriage': f' {who1} was possibly living in {town}.'}[kind]
        bkey = f"{n}-{c0['year']}-{kind}-{c0['row_id'].lower()}-{cert_word(doubt)}"
        b = beat('familycivil', bkey, f"{slug}:ch:{thread['key']}", first, cap, place,
                 certainty=cert_word(doubt), basis=first['association']['basis'], events=ids)
        if tr := cs.civil_transcript([e['civil']['row_id'] for e in group]):
            b['transcript'] = tr         # what the source rows hold, in the player's transcription panel; no image
        out.append(b)
    return out


def civil_record_name(events):
    """One record as a line of the list: the child or the person who died, or the groom and the bride."""
    c = events[0]['civil']
    if c['kind'] != 'marriage':
        return c['subject']
    pair = (c['subject'], c.get('spouse', ''))
    if c['role'] == 'bride':
        pair = pair[::-1]
    return ' and '.join(x for x in pair if x)


def civil_index_transcript(events, town):
    """The records behind the overview, one line each, grouped by kind and in time order. A line opens what its
    source row holds, the same panel as the family's own beat."""
    records = {}
    for e in sorted(events, key=lambda e: (e['sort'], e['id'])):
        records.setdefault(e['civil']['row_id'], []).append(e)
    rows = []
    for kind, heading in (('birth', 'Births'), ('marriage', 'Marriages'), ('death', 'Deaths')):
        found = [(i, evs) for i, evs in records.items() if evs[0]['civil']['kind'] == kind]
        if not found:
            continue
        rows.append({'group': True, 'ref': '', 'name': heading, 'rent': '', 'note': ''})
        for row_id, evs in found:
            name = civil_record_name(evs)
            if all(e['civil']['doubt'] for e in evs):
                name += ' (possibly here)'
            row = {'ref': str(evs[0]['civil']['year']), 'name': name, 'rent': '', 'note': ''}
            if record := cs.civil_transcript([row_id]):
                row['record'] = record
            rows.append(row)
    return {'title': f'Civil records, {town}', 'refhead': 'Year', 'renthead': '', 'rows': rows,
            'credit': 'Tap a name to see the record. Civil Records, irishgenealogy.ie.'}


def civil_summary_beat(ev, place, events=()):
    """The civil records as one milestone beside the register and the census: what has been gathered for the townland."""
    town = place['name']
    parts = [plural(ev['counts'][k], k[:-1] if ev['counts'][k] == 1 else k, k) for k in ('births', 'marriages', 'deaths') if ev['counts'][k]]
    listed = parts[0] if len(parts) == 1 else ', '.join(parts[:-1]) + ' and ' + parts[-1]
    lab = ev['date']['label']
    when = 'between ' + lab.replace(' to ', ' and ') if ' to ' in lab else 'in ' + lab
    cap = f'The civil records gathered so far name {town} in {listed}, {when}.'
    doubt = ev['doubtful']
    if doubt:
        cap += f" {capital(plural(doubt, 'of them is', 'of them are'))} possibly at {town}."
    b = beat('civil', 'summary', f"{place['townland']}:ch:civil", ev, cap, place,
             certainty='possible' if doubt else 'stated', basis=ev['association']['basis'], events=[ev['id']])
    if events:
        b['transcript'] = civil_index_transcript(events, town)
    return b


def census_counts(ev):
    m = re.match(r'(\d+) people in (\d+) households', ev['text'])
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def census_beat(ev, place, names=(), media=()):
    y = ev['date']['label']
    people, houses = census_counts(ev)
    town = place['name']
    if people is None:
        cap = f'{town} had a return in {y}.'
    else:
        patterns = [f"In {y}, {num(people)} people in {plural(houses, 'household', 'households')} lived in {town}.",
                    f"{town} had {num(people)} people in {plural(houses, 'household', 'households')} in {y}."]
        cap = patterns[pick(ev['id'], len(patterns))]
    if names and people is not None:
        cap += f' Heads of household included {name_list(names)}.'
    counts = {'people': people, 'households': houses} if people is not None else None
    return beat('census', y, f"{place['townland']}:ch:{y}", ev, cap, place,
                basis=ev['association']['basis'], events=[ev['id']], counts=counts, media=media)


def census_returns_beat(cens, place, names=(), media=()):
    """All the census returns in one milestone, so the townland section lays the sources out briefly. The
    individual years come back in each family's own thread."""
    counts = [census_counts(e) for e in cens]
    town = place['name']
    years = [e['date']['label'] for e in cens]
    when = ', '.join(years[:-1]) + ' and ' + years[-1]
    if any(p is None for p, _ in counts):
        cap = f'{town} had returns in {when}.'
    else:
        ppl = ', '.join(str(p) for p, _ in counts[:-1]) + ' and ' + str(counts[-1][0])
        hh = ', '.join(str(h) for _, h in counts[:-1]) + ' and ' + str(counts[-1][1])
        cap = f'The censuses of {when} counted {ppl} people in {town}, in {hh} households.'
        if names:
            cap += f' Heads of household included {name_list(names)}.'
    # the milestone shows the people of each return as dots, one colour for each household. Where form images
    # are held they are the pages after the dots (the player swipes from one to the other).
    returns = None
    if not any(p is None for p, _ in counts):
        returns = {'returns': []}
        for e, y, (p, h) in zip(cens, years, counts):
            r = {'year': y, 'people': p, 'households': h}
            sizes = e.get('household_sizes')
            if sizes and sum(sizes) == p and len(sizes) == h:
                r['sizes'] = sizes
            returns['returns'].append(r)
    b = beat('census', 'returns', f"{place['townland']}:ch:census", cens[0], cap, place,
             basis=cens[0]['association']['basis'], events=[e['id'] for e in cens], media=media, counts=returns)
    b['time']['label'] = f'{years[0]} to {years[-1]}'
    # after the dots, the heads of household of each return as its own list, then the form images
    lists = [heads_transcript(e, place['name']) for e in cens]
    if returns and all(lists):
        b['lists'] = lists
        b['duration_ms'] += PHOTO_MS * len(lists)
    return b


def heads_transcript(ev, town):
    """The heads of household of one census return, in the order the return lists the households (the order of the
    dots), as a transcription panel: household number, name as returned and age."""
    heads = ev.get('heads') or []
    if not heads:
        return None
    y = ev['date']['label']
    return {'title': f'Heads of household, {y}, {town}', 'refhead': 'Household', 'renthead': 'Age', 'year': y,
            'rows': [{'ref': str(n), 'name': f"{h['f']} {h['s']}".strip(), 'rent': '' if h['a'] is None else str(h['a']), 'note': '',
                      'people': [{'r': m['r'], 'name': f"{m['f']} {m['s']}".strip(), 'age': '' if m['a'] is None else str(m['a'])} for m in h.get('members') or []]}
                     for n, h in enumerate(heads, 1)],
            'credit': f'As returned in the {y} census, spellings as recorded. National Archives of Ireland.'}


def register_index_transcript(events, register, town):
    """The entries behind the register milestone, one line each, baptisms then marriages in time order. A line opens
    the entry as transcribed, with its register page where held: the civil records list, for the parish register."""
    rows = []
    found = sorted((e for e in events if e.get('register') == register), key=lambda e: (e['sort'], e['id']))
    for kind, heading in (('baptism', 'Baptisms'), ('marriage', 'Marriages')):
        group = [e for e in found if e['type'] == kind]
        if not group:
            continue
        rows.append({'group': True, 'ref': '', 'name': heading, 'rent': '', 'note': ''})
        for e in group:
            if kind == 'baptism':
                name = e['title'][len('Baptism of '):] if e['title'].startswith('Baptism of ') else e['title']
            else:
                name = ' and '.join(p['name'] for role in ('groom', 'bride') for p in e['people'] if p['role'] == role)
            if e['association']['basis'] in ('page_place_doubtful', 'linked_record_doubtful'):
                name += ' (possibly here)'
            record = register_transcript(e, need_image=False)
            if e.get('linked'):
                record['credit'] += ' The entry gives no townland: it is placed from another record of the couple.'
            rows.append({'ref': str(year_of(e)), 'name': name, 'rent': '', 'note': '', 'record': record})
    if not rows:
        return None
    credit = f'Tap a name to see the entry. {register.capitalize()} parish register, National Library of Ireland.'
    if any(e.get('linked') for e in found):
        credit += ' Marriages are placed from other records.'
    return {'title': f'Parish register, {town}', 'refhead': 'Year', 'renthead': '', 'rows': rows, 'credit': credit}


def register_beat(ev, place, names=(), events=()):
    """The parish register as one milestone: how many baptisms and marriages it holds for the townland."""
    town = place['name']
    n, m = ev['baptisms'], ev['marriages']
    counted = []
    if n:
        counted.append(f"{num(n)} {'baptism' if n == 1 else 'baptisms'}")
    if ev['marriages_placed'] and m:
        counted.append(f"{num(m)} {'marriage' if m == 1 else 'marriages'}")
    entries = register_index_transcript(events, ev.get('register', 'tawnawilly'), town)
    cap = f"The parish register of {ev.get('parish', 'Tawnawilly')} records {' and '.join(counted)}"
    lab = ev['date']['label']
    when = 'between ' + lab.replace(' to ', ' and ') if ' to ' in lab else 'in ' + lab
    if ev['marriages_placed']:
        cap += f" at {town} {when}."
        if ev.get('marriages_linked') and not entries:      # with the list, its foot says this
            cap += ' Its marriage entries give no townland, so the marriages are placed from other records.'
    else:
        cap += f" at {town} {when}. Its marriage entries give no townland, so none are placed here."
    b = beat('register', ev.get('register', 'tawnawilly'), f"{place['townland']}:ch:register", ev, cap, place,
             basis=ev['association']['basis'], events=[ev['id']],
             media=[COVER_FILE] if ev.get('cover', True) and not entries else [])
    if entries:
        b['transcript'] = entries
    return b


def parent_name(e):
    """The person a register event names for its family: for a baptism the father, else the mother when no father is
    recorded; for a marriage the party who lived at the townland (the groom unless only the bride did)."""
    if e['type'] == 'marriage':
        return next((p['name'] for p in e['people'] if p['role'] == e.get('whose', 'groom')), '')
    for role in ('father', 'mother'):
        who = next((p['name'] for p in e['people'] if p['role'] == role), '')
        if who:
            return who
    return ''


def register_families(threads, baps, labels, slug):
    """A family is a surname, and the parish register is one of the records. A baptism whose father's surname
    is no family yet makes one, and every baptism widens where its family appears. Returns how many families
    the register added. Only for families told by the records alone: the user's own family beats are left as
    they wrote them."""
    by_key = {}
    for t in threads:
        for k in t.get('spellings', ()):
            by_key.setdefault(k, t)
    years, added, nxt = {}, 0, 1 + max([int(t['id'].rsplit(':', 1)[1]) for t in threads] or [0])
    for e in baps:
        father = parent_name(e)
        if not father:
            continue
        sur = father.split()[-1]
        k = vr_key(sur)
        t = by_key.get(k)
        if t is not None and not t.get('auto'):
            continue            # a family the user wrote is left as they wrote it
        if t is None:
            label = labels(sur) if labels else sur.title()
            spell = labels.spellings_of(label) if labels else {k}
            t = sf.register_thread(slug, nxt, label, spell | {k}, [int(e['sort'][:4])])
            nxt += 1
            added += 1
            threads.append(t)
            for kk in t['spellings']:
                by_key.setdefault(kk, t)
        years.setdefault(t['id'], []).append(int(e['sort'][:4]))
    for t in threads:
        if t['id'] in years:
            sf.add_register_years(t, years[t['id']])
    return added


def civil_sentence(t):
    """What the civil registers add to a family, for its header slide: the births, marriages and deaths told in its thread
    that are stated at the townland (a possible one is told in its own beat, with its doubt)."""
    rows = {}
    for e in t.get('civil', []):
        if not e['civil']['doubt']:
            rows.setdefault(e['civil']['row_id'], e['civil'])
    if not rows:
        return ''
    counts = {k: sum(1 for c in rows.values() if c['kind'] == k) for k in ('birth', 'marriage', 'death')}
    parts = [plural(n, k, k + 's') for k, n in counts.items() if n]
    listed = parts[0] if len(parts) == 1 else ', '.join(parts[:-1]) + ' and ' + parts[-1]
    years = sorted(c['year'] for c in rows.values())
    when = f'in {years[0]}' if years[0] == years[-1] else f'from {years[0]} to {years[-1]}'
    return f' The civil registers add {listed}, {when}.'


def family_head_beat(t, place, written=()):
    """The header slide of a family: where it appears in the records, from first to last."""
    pe = t['presence']
    first, last = pe['first'], pe['last']
    span = f'from {first} to {last}' if first != last else f'in {first}'
    cap = f"The {t['label']} family appear in the records {span}." + civil_sentence(t) + also_found(family_spellings(t, written))
    b = beat('familyhead', t['id'].rsplit(':', 1)[1], f"{place['townland']}:ch:{t['key']}", pe,
             cap, place, certainty='stated',
             basis='census_surname', events=[pe['id']] + [e['id'] for e in t.get('civil', []) if not e['civil']['doubt']])
    b['time']['label'] = f"The {t['label']} family"
    return b


def family_valuation_beat(thread, place, media=()):
    """The family's holdings in Griffith's: who is listed, the lines themselves, and the page they are printed on.
    A list, so a family with no transcribed holding adds nothing. No number goes in the caption."""
    ev = thread.get('valuation')
    if not ev:
        return []
    names = list(dict.fromkeys(r['occ'].replace(', sen.', ' senior').replace(', jun.', ' junior') for r in ev['rows']))
    listed = name_list(names) if len(names) <= 4 else ', '.join(names[:3]) + ' and others of the name'
    cap = f"Griffith's Valuation lists {listed} in {place['name']}."
    pages = {r['page'] for r in ev['rows']}
    shown = [m for m in media if (p := re.search(r'-p0*(\d+)-', m)) and int(p.group(1)) in pages]
    b = beat('familyvaluation', thread['id'].rsplit(':', 1)[1], f"{place['townland']}:ch:{thread['key']}", ev, cap, place,
             basis=ev['association']['basis'], events=[ev['id']], media=shown)
    b['transcript'] = {'title': f"Griffith's Valuation, {place['name']}", 'refhead': 'Lot', 'renthead': 'Valuation',
                       'rows': [{'ref': r['lot'], 'name': r['occ'], 'rent': r['total'], 'note': ''} for r in ev['rows']],
                       'credit': "Transcribed from the printed page of Griffith's Valuation."}
    return [b]


def family_census_beat(ev, place, thread):
    """One family's households in one census year, told in the family's own thread."""
    y, town = ev['date']['label'], place['name']
    groups = ev['groups']
    counts = [len(fn) for _, fn in groups]
    total = sum(counts)
    bits = [f"{num(c)} {lab} " + ('household' if c == 1 else 'households') for (lab, _), c in zip(groups, counts)]
    cap = f"{town} had {' and '.join(bits)} in {y}"
    named = [f for f in groups[0][1] if f] if len(groups) == 1 and not ev.get('unclear_heads') else []
    cap += f', headed by {sf._heads_phrase(named)}.' if named else '.'
    key = ev['id'].split(':familycensus:')[1].replace(':', '-')
    b = beat('familycensus', key, f"{place['townland']}:ch:{thread['key']}", ev, cap, place, certainty='stated',
             basis=ev['association']['basis'], events=[ev['id']])
    if tr := census_household_transcript(ev, town):
        b['transcript'] = tr         # the household as returned, names scrolling above the caption; no image
    return b


def census_household_transcript(ev, town):
    """The people of the family's households in one census year, as the return lists them: relation to the head,
    name and age. Used where there is no form image, so the names carry the moment (the Druminnin estate technique)."""
    houses = [h for h in ev.get('households') or [] if h]
    if not houses:
        return None
    rows = []
    for n, h in enumerate(houses, 1):
        if len(houses) > 1:
            rows.append({'ref': '', 'name': f'Household {n}', 'rent': '', 'note': '', 'group': True})
        rows += [{'ref': m['r'], 'name': f"{m['f']} {m['s']}".strip(), 'rent': '' if m['a'] is None else str(m['a']), 'note': ''} for m in h]
    y = ev['date']['label']
    return {'title': f'Census of Ireland {y}, {town}', 'refhead': 'Relation to head', 'renthead': 'Age', 'rows': rows,
            'credit': f'As returned in the {y} census, spellings as recorded. National Archives of Ireland.'}


def photo_beats(feed_events, by_event, place):
    out = []
    for ev in feed_events:
        for r in by_event.get(ev['id'], []):
            cap = f"A photograph: {r['caption'].rstrip('.')}."
            chapter = f"{place['townland']}:ch:" + ('1850s' if ev['type'] == 'valuation' else
                                                     'baptisms' if ev['type'] == 'baptism' else ev['date']['label'])
            out.append(beat('photo', r['file'], chapter, ev, cap, place, basis='media_attached_to_event',
                            events=[ev['id']], media=[r['file']]))
    return out


def dated_photo_beats(rows, place):
    """A photograph with a plain four figure year in its `date` and no event is placed by that year.
    The year is the one the user gave, so the beat is stated. The caption is the media.csv caption."""
    out = []
    for r in rows:
        y = (r.get('date') or '').strip()
        if not re.fullmatch(r'\d{4}', y):
            continue
        ref = {'date': {'kind': 'year', 'label': y, 'iso': y}, 'sort': f'{y}-07-01', 'approximate_sort': True}
        cap = f"A photograph from {y}: {r['caption'].rstrip('.')}."
        out.append(beat('photo', r['file'], f"{place['townland']}:ch:{y}", ref, cap, place,
                        basis='dated_photograph', media=[r['file']]))
    return out


def census_exploration_beats(events, place):
    """One census return walked through house by house: a list of the households to choose from, then one
    moment for each. `events` are the household events of one return (tools/story_destinations.py)."""
    if not events:
        return []
    y, town, slug = events[0]['date']['label'], place['name'], place['townland']
    chapter, basis = f'{slug}:ch:census{y}', events[0]['association']['basis']
    homes = []
    for ev in events:
        n = len(ev['members'])
        who = f"{ev['head']} headed a household of {num(n)}" if ev['head'] else f'There was a household of {num(n)}'
        b = beat('household', f"{y}-{ev['number']}", chapter, ev, f'{who} in {town} in {y}.', place,
                 basis=basis, events=[ev['id']])
        b['transcript'] = sd.household_transcript(ev, town)
        homes.append(b)
    n = len(events)
    cap = f"Here {'is' if n == 1 else 'are'} the {plural(n, 'household', 'households')} of {town} in {y}."
    index = beat('householdindex', y, chapter, events[0], cap, place, basis=basis, events=[e['id'] for e in events])
    index['transcript'] = sd.index_transcript(events, [b['id'] for b in homes], town)
    out = [index] + homes
    for b in out:
        b['thread'] = {'id': f'{slug}:source:census{y}', 'label': f'{y} census'}
    return out


def closing_beat(events, place, later=None):
    last = events[-1]
    people, houses = census_counts(last) if last['type'] == 'census' else (None, None)
    y = span_label(last)
    cap = (f"The story reaches {y} here, with {plural(houses, 'household', 'households')} in {place['name']}."
           if houses else f'The story reaches {y} here.')
    if later:
        ly = later['date']['label']
        cap = f'The story reaches {ly} here.'
        return beat('closing', 'end', f"{place['townland']}:ch:{ly}", later, cap, place,
                    basis=last['association']['basis'], events=[last['id']])
    return beat('closing', 'end', f"{place['townland']}:ch:" + (last['date']['label'] if last['type'] == 'census' else
                                                 'civil' if last['type'] == 'civil' else
                                                 '1850s' if last['type'] == 'valuation' else 'marriages' if last['type'] == 'marriage' else 'baptisms'),
                last, cap, place, basis=last['association']['basis'], events=[last['id']])


# ---------------------------------------------------------------- checks

def evidence_numbers(b, by_id):
    """Numbers the beat may use: those in its source events, in its time label, and counts derived from
    the evidence list itself."""
    allowed = set()
    texts = [b['time']['label'], b['time'].get('iso', '')]
    for eid in b['evidence']['events']:
        ev = by_id.get(eid)
        if ev:
            texts += [ev['title'], ev['text'], ev['date']['label'], ev['date']['iso']]
            texts += [p[k] for p in ev.get('uncertain') or () for k in ('a', 'b')]      # the readings a disputed entry names
    for t in texts:
        allowed |= numbers_in(t)
    n = len(b['evidence']['events'])
    allowed |= set(range(0, n + 1))
    return allowed


def hedge_in(caption, phrase):
    """True when the caption hedges with this phrase. The phrase is matched as whole words, in lower case or
    opening a sentence, so a surname such as Likely (Mullanasole census) is not read as a hedge."""
    opening = phrase[:1].upper() + phrase[1:]
    return bool(re.search(r'\b' + re.escape(phrase) + r'\b|(?:^|[.!?]\s+)' + re.escape(opening) + r'\b', caption))


def check_beat(b, by_id, known_ids, extra=frozenset()):
    """Return a list of problems for one beat. Empty means it passes."""
    problems = []
    for f in REQUIRED:
        if b.get(f) in (None, '', {}):
            problems.append(f'missing {f}')
    if problems:
        return problems
    if b['kind'] not in KIND_ORDER:
        problems.append('unknown kind ' + b['kind'])
    if b['place'].get('camera') not in CAMERAS:
        problems.append('bad camera')
    if b['scene'].get('stage') not in STAGES:
        problems.append(f"bad stage {b['scene'].get('stage')!r}: the only supported stage is 'map'")
    cert = b['evidence'].get('certainty')
    if cert not in CERTAINTY:
        problems.append('bad certainty')
    for eid in b['evidence']['events']:
        if eid not in known_ids:
            problems.append('evidence event not found: ' + eid)
    cap, low = b['caption'], b['caption'].lower()
    if any(d in cap for d in DASHES):
        problems.append('caption has a dash character')
    for phrase in SOURCE_TALK:
        if phrase in low:
            problems.append('source talk: ' + phrase)
    for phrase in HEDGES:
        if hedge_in(cap, phrase):
            problems.append('hedge: ' + phrase)
    count = len(re.findall(r'\bpossibly\b', low))
    if cert == 'possible' and count != 1:
        problems.append('a possible beat must say "possibly" once')
    if cert != 'possible' and count:
        problems.append('"possibly" on a beat that is not possible')
    loose = numbers_in(cap) - evidence_numbers(b, by_id) - set(extra)
    if loose:
        problems.append('number not in the evidence: ' + ', '.join(str(x) for x in sorted(loose)))
    return problems + sc.claim_problems(b, by_id)


def privacy_refusals(events, today):
    """A baptism must be 100 or more years old and a marriage 75. Census returns to 1926 are exempt (docs/ASSISTANT_GUIDE.md)."""
    keep, refused = [], []
    for ev in events:
        if ev['type'] == 'baptism' and today.year - year_of(ev) < BAPTISM_MIN_AGE:
            refused.append((ev['id'], 'under 100 years old, no beat built'))
        elif ev['type'] == 'marriage' and today.year - year_of(ev) < MARRIAGE_MIN_AGE:
            refused.append((ev['id'], 'under 75 years old, no beat built'))
        else:
            keep.append(ev)
    return keep, refused


# ---------------------------------------------------------------- assembly

def chapter_title(key, beats, display, threads=None):
    if threads and key in threads:
        return f'The {threads[key]} family'
    if key == 'intro':
        return display
    if key == '1850s':
        return 'The land'
    if key == 'families':
        return f'The families of {display}'
    if key.startswith('census') and key[6:].isdigit():
        return f'{key[6:]} census'
    if key == 'register':
        return 'The parish register'
    if key == 'civil':
        return 'Civil records'
    if key == 'census':
        return beats[0]['time']['label']
    if key == 'marriages':
        years = sorted({b['time']['sort'][:4] for b in beats if b['kind'] == 'marriage'})
        return 'Marriages' if not years else 'Marriages, ' + (years[0] if len(years) == 1 else f'{years[0]} to {years[-1]}')
    if key == 'baptisms':
        years = sorted({b['time']['sort'][:4] for b in beats if b['kind'] == 'baptism'})
        if not years:
            return 'Baptisms'
        return 'Baptisms, ' + (years[0] if len(years) == 1 else f'{years[0]} to {years[-1]}')
    return key


def generate(display, slug, place_record, events, by_event=None, header=None, today=None, dated=None, parish_files=None, griffiths_files=None, fam=None, census_files=None, census_rows=None):
    """Pure: build the story dict and the list of refused items from already collected inputs."""
    today = today or datetime.date.today()
    by_event = by_event or {}
    header = header or []
    events, refused = privacy_refusals(events, today)
    events = sorted(events, key=lambda e: (e['sort'], bt.TYPE_ORDER.get(e['type'], 9), e['id']))
    place = {'townland': slug, 'name': display, 'logainm_id': str(place_record.get('logainm_id', '')),
             'lat': _num(place_record.get('latitude')), 'lon': _num(place_record.get('longitude'))}
    dated_beats = dated_photo_beats(dated or [], place) if events and enough_for_story(events) else []
    later = None
    if dated_beats:
        top = max(dated_beats, key=lambda b: b['time']['sort'])
        if top['time']['sort'] > events[-1]['sort']:
            later = {'date': {'kind': 'year', 'label': top['time']['label'], 'iso': top['time']['iso']},
                     'sort': top['time']['sort'], 'approximate_sort': True}
    fam = fam or {}
    nm = fam.get('names') or {}
    threads = fam['threads'] if fam.get('threads') is not None else []
    for t in threads:
        t['key'] = 'family-' + t['id'].rsplit(':', 1)[1]
    parish, barony = place_names(place_record)
    if threads and any(x.get('auto') for x in threads):
        added = register_families(threads, [e for e in events if e['type'] in ('baptism', 'marriage')], nm.get('labels'), slug)
        for x in threads:
            x.setdefault('key', 'family-' + x['id'].rsplit(':', 1)[1])
        if added:
            nm = dict(nm, families=nm.get('families', 0) + added)
    if fam.get('civil'):     # a civil record joins the thread of its family, told by the records or written by the user
        left, civil_added = join_civil(threads, fam.get('civil') or [], nm.get('labels'), slug)
        refused = refused + left
        if civil_added:
            nm = dict(nm, families=nm.get('families', 0) + civil_added)
    if any(x.get('auto') for x in threads) and any(not x.get('auto') for x in threads):   # the user's family beats stand for several surnames at times
        nm = dict(nm, families=len(threads))          # so the title counts the families told, not the surnames
    civil_years = sorted({e['civil']['year'] for t in threads for e in t.get('civil', [])})
    a0 = span_label(events[0]) if events else ''
    z0 = later['date']['label'] if later else (span_label(events[-1]) if events else '')
    span_a, span_z = widen_span(a0, z0, civil_years)
    civil_evs = sorted((e for t in threads for e in t.get('civil', [])), key=lambda e: (e['sort'], e['id']))
    span_ids = ([civil_evs[0]['id']] if span_a != a0 else []) + ([civil_evs[-1]['id']] if span_z != z0 else [])
    beats = [title_beat(display, place_record.get('name_ga', ''), events, place, header,
                        span_z, nm.get('families', 0), parish, barony, span_a, span_ids,
                        townland_spellings(place['logainm_id'], display))]
    # every surname as the townland's records write it, for the family header slides
    written = list(fam.get('written') or ())
    written += [parent_name(e).split()[-1] for e in events if e['type'] in ('baptism', 'marriage') and parent_name(e)]
    written += [e['civil']['surname'] for t in threads for e in t.get('civil', [])]
    tbeats = {}
    note = ''
    if not enough_for_story(events + list(fam.get('civil') or ())):
        note = 'Fewer than two events are held, so there is no story to play yet.'
    else:
        vals = [e for e in events if e['type'] == 'valuation']
        baps = [e for e in events if e['type'] == 'baptism']
        mars = [e for e in events if e['type'] == 'marriage']
        cens = [e for e in events if e['type'] == 'census']
        beats += [estate_beat(e, place, (nm.get('estate') or {}).get(e['date']['label'], ())) for e in events if e['type'] == 'estate']
        ov = load_overlay(slug)
        shading = load_shading(slug) if ov else {}
        if ov:
            ev1825 = next((e for e in events if e['type'] == 'estate' and e['date']['label'] == ov['year']), None)
            if ev1825:
                beats.append(overlay_beat(ev1825, place, ov))
        beats += [valuation_beat(e, place, griffiths_files or (), nm.get('valuation') or ()) for e in vals]
        by_thread = {t['id']: t for t in threads}
        for e in events:
            if e['type'] == 'family' and e['id'] in by_thread:
                t = by_thread[e['id']]
                fb = family_beat(e, place)
                if ov and shading.get(t['label']):
                    b = ov['bounds']
                    fb['overlay'] = {'file': ov['file'], 'credit': ov['credit'], 'shade': shading[t['label']],
                                     'bounds': [[b['south'], b['west']], [b['north'], b['east']]]}
                fb['chapter'] = f"{slug}:ch:{t['key']}"
                fb['time']['label'] = f"The {t['label']} family"
                if t['start_sort'] < fb['time']['sort']:
                    fb['time']['sort'] = t['start_sort']
                head = [family_head_beat(t, place, written)] if t.get('presence') else []
                tbeats[t['id']] = head + [fb] + family_valuation_beat(t, place, griffiths_files or ()) + [family_census_beat(x, place, t) for x in t['events']]
            elif e['type'] == 'family':
                beats.append(family_beat(e, place))
        for t in threads:       # a family told by the records alone (a surname), with no authored caption
            if t.get('auto') and t.get('presence') and t['id'] not in tbeats:
                tbeats[t['id']] = ([family_head_beat(t, place, written)] + family_valuation_beat(t, place, griffiths_files or ())
                                   + [family_census_beat(x, place, t) for x in t['events']])
        # a baptism joins the thread of the family named by the father's surname; the rest stay in the townland story
        # a register marriage placed by its own civil entry is told on the civil card, not as a second card
        held = {c['civil']['row_id'] for t in threads if t['id'] in tbeats for c in t.get('civil', [])}
        both = {e['linked'][0]['evidence_row_id']: e for e in mars if e.get('linked')
                and e['linked'][0]['source'] == 'civil_marriage' and e['linked'][0]['evidence_row_id'] in held}
        mars = [e for e in mars if e not in both.values()]
        evidence = {x['source']['reference']: x for x in baps}
        evidence.update({c['civil']['row_id']: c for t in threads for c in t.get('civil', [])
                         if c['civil']['kind'] == 'birth'})
        evidence.update({c['civil']['row_id']: c for c in fam.get('civil') or () if c['civil']['kind'] == 'birth'})
        left = []
        for e in baps + mars:
            if e['type'] == 'marriage':
                father = parent_name(e)
            else:
                father = parent_name(e) if any(x.get('auto') for x in threads) else next((p['name'] for p in e['people'] if p['role'] == 'father'), '')
            home = next((t for t in threads if t['id'] in tbeats and father and
                         vr_key(father.split()[-1]) in set(t.get('spellings', ()))), None)
            if home:
                for bb in (marriage_beats([e], place, parish_files or (), evidence=evidence) if e['type'] == 'marriage'
                           else baptism_beats([e], place, parish_files or ())):
                    bb['chapter'] = f"{slug}:ch:{home['key']}"
                    tbeats[home['id']].append(bb)
            else:
                left.append(e)
        for t in threads:
            if t['id'] in tbeats and t.get('civil'):
                for b in civil_beats(t, place):
                    for row_id, e in both.items():
                        if any(i.split(':')[2:3] == [row_id] for i in b['evidence']['events']):
                            marriage_composite(b, e, display)
                    tbeats[t['id']].append(b)
        reg = fam.get('register')
        if reg:
            beats.append(register_beat(reg, place, events=events))
        if fam.get('civil_summary'):
            beats.append(civil_summary_beat(fam['civil_summary'], place, fam.get('civil') or ()))
        beats += baptism_beats([e for e in left if e['type'] == 'baptism'], place, parish_files or ())
        beats += marriage_beats([e for e in left if e['type'] == 'marriage'], place, parish_files or (), evidence=evidence)
        if len(cens) > 1 and threads:
            seen = list(dict.fromkeys(x for e in cens for x in (nm.get('census') or {}).get(e['date']['label'], ())))
            # the milestone for all the returns shows the forms of the latest return that has them
            latest = max((y for y in (census_files or {})), default=None)
            beats.append(census_returns_beat(cens, place, seen[:3], (census_files or {}).get(latest, ())))
        else:
            beats += [census_beat(e, place, (nm.get('census') or {}).get(e['date']['label'], ()),
                                  (census_files or {}).get(e['date']['label'], ())) for e in cens]
        beats += photo_beats(events, by_event, place)
        beats += dated_beats
        beats.append(closing_beat(events or civil_evs, place, later))
    # the civil overview is dated at its first year, but the townland's moments run in time order: it never falls after
    # the last of the others (a townland whose only civil record is a death long after the returns)
    civil_overview = [b for b in beats if b['kind'] == 'civil']
    if civil_overview:
        last = max([b['time']['sort'] for b in beats if b['kind'] != 'civil'] or [civil_overview[0]['time']['sort']])
        for b in civil_overview:
            b['time']['sort'] = min(b['time']['sort'], last)
    order = lambda b: (b['time']['sort'], KIND_ORDER[b['kind']], b['id'])
    # the title opens the story: it is dated no later than the earliest beat (the register beat is dated
    # 1 January of its first year, which can fall before the first baptism the title was dated from)
    # with civil records alone the title has no date of its own, so it takes the earliest of the others
    beats[0]['time']['sort'] = min(b['time']['sort'] for b in (beats if events else beats[1:] or beats))
    beats.sort(key=order)
    closing = [b for b in beats if b['kind'] == 'closing']
    beats = [b for b in beats if b['kind'] != 'closing']
    picked = set(fam.get('highlights') or [])
    first_told, rest = [], []
    for t in threads:
        if t['id'] not in tbeats:
            continue
        tb = sorted(tbeats[t['id']], key=order)
        for b in tb:
            b['thread'] = {'id': t['id'], 'label': t['label']}
        (first_told if t['id'] in picked else rest).append(tb)
    for group in (first_told, rest):
        group.sort(key=lambda tb: order(tb[0]))
    # house by house through a census return, where the held return is complete enough
    explored, home_events = [], []
    if not note:
        for e in events:
            y = e['date']['label']
            if e['type'] == 'census' and y in sd.CENSUS_EXPLORATIONS:
                found = sd.household_events(slug, e, (census_rows or {}).get(y))
                home_events += found
                explored += census_exploration_beats(found, place)
    # the townland's own story ends at the closing card, where the viewer chooses. The families (the user's
    # highlights first) and the census follow it, each a track of its own, and none plays unasked
    beats = beats + closing + [b for tb in first_told + rest for b in tb] + explored
    extra_events = [x for t in threads for x in t['events'] + [v for v in (t.get('presence'), t.get('valuation')) if v] + t.get('civil', [])] + ([fam['register']] if fam.get('register') else []) + ([fam['civil_summary']] if fam.get('civil_summary') else [])
    extra_events += home_events
    by_id = {e['id']: e for e in events + extra_events}
    known = set(by_id)
    years = {int(b['time']['sort'][:4]) for b in dated_beats} | {nm.get('families', 0)}
    known |= set(by_id)
    for b in beats:
        problems = check_beat(b, by_id, known, years if b['kind'] == 'title' else ())
        if problems:
            raise ValueError(b.get('id', '?') + ': ' + '; '.join(problems))
    ids = [b['id'] for b in beats]
    if len(ids) != len(set(ids)):
        raise ValueError('duplicate beat ids')
    chapters, order, seen_keys = {}, [], {}
    for b in beats:
        key = b['chapter'].split(':ch:')[1]
        if order and order[-1][0] == key:
            chapters[order[-1][1]].append(b)
            b['chapter'] = f'{slug}:ch:{order[-1][1]}'
            continue
        n = seen_keys.get(key, 0)
        seen_keys[key] = n + 1
        cid = key if n == 0 else f'{key}-{n + 1}'      # a moment that comes back to a chapter (the closing card) is its own chapter
        order.append((key, cid))
        chapters[cid] = [b]
        b['chapter'] = f'{slug}:ch:{cid}'
    doc = {
        'schema': SCHEMA, 'townland': display, 'slug': slug,
        'generated_by': 'donegal-townlands.build_story',
        'title': display,
        'span': {'from': span_a, 'to': span_label(events[-1]) if events and not civil_years else span_z},
        'chapters': [{'id': f'{slug}:ch:{cid}', 'title': chapter_title(k, chapters[cid], display, {t['key']: t['label'] for t in threads}), 'beats': chapters[cid]}
                     for k, cid in order],
    }
    if note:
        doc['note'] = note
    return doc, refused


def _num(v):
    try:
        return round(float(v), 6)
    except (TypeError, ValueError):
        return None


def page_sources(doc, events):
    """What the footnotes name: for each event a beat cites, the third-party sources behind it, as
    {label, url}. Internal process (association basis, event ids) is never shown.
    A family beat is built from our own family holdings, so it names the records they join: the estate
    records and Griffith's, and a census year only where the caption speaks of it."""
    by_id = {e['id']: e for e in events}

    def one(ev):
        src = ev.get('source') or {}
        return {'label': src.get('label', ''), 'url': src.get('url', '')} if src.get('label') else None

    def readings(ev):
        """A disputed entry shows both readings as the readers wrote them, in the records behind the beat."""
        return [{'label': f'{name} reading: {text}', 'url': ''}
                for name, text in zip(('First', 'Second'), ev.get('readings') or ()) if text]

    out = {}
    for c in doc['chapters']:
        for b in c['beats']:
            if b['kind'] == 'title' and b['place'].get('logainm_id'):
                out[b['id']] = [{'label': 'Logainm, the placenames database of Ireland',
                                 'url': 'https://www.logainm.ie/en/' + b['place']['logainm_id']}]
            for eid in b['evidence']['events']:
                ev = by_id.get(eid)
                if not ev or eid in out:
                    continue
                if ev['type'] == 'family':
                    pool = [e for e in events if e['type'] in ('estate', 'valuation')]
                    pool += [e for e in events if e['type'] == 'census' and e['date']['label'] in ev['text']]
                else:
                    pool = [ev]
                seen, rows = set(), []
                for e in pool:
                    for row in [one(e)] + readings(e):
                        if row and row['label'] not in seen:
                            seen.add(row['label'])
                            rows.append(row)
                out[eid] = rows
    return out


explore_block = sd.explore_block


def _payload(doc, found, outline=None, events=None):
    """The data for one story. Pure: the same inputs give the same bytes. `outline` is the
    townland's boundary geometry (WGS84), drawn on the map and used to frame it; with none the page frames the
    place point at zoom 16 as before. It goes into the page only, never into story.json. `events` are the
    case's events, from which the footnote sources are named (page only, also never in story.json)."""
    media = {}
    used = {f for c in doc['chapters'] for b in c['beats'] for f in b.get('media', [])}
    if COVER_FILE in used:
        media[COVER_FILE] = dict(COVER_MEDIA)
    for r in found['rows']:
        media[r['file']] = {'caption': r.get('caption', ''), 'alt': r.get('alt', ''),
                            'source': r.get('source', ''), 'lat': r.get('lat', ''), 'lon': r.get('lon', '')}
        if r.get('scope') == 'griffiths':
            media[r['file']]['zoom'] = 'page'               # a printed page: the player offers to enlarge it
        if found.get('base_url'):
            media[r['file']]['url'] = found['base_url'] + quote(r['file'], safe='/')
        for key in ('credit', 'focus', 'reference', 'date'):
            if r.get(key):
                media[r['file']][key] = r[key]
    # the credits the page must show: only those of images a beat actually uses
    keys = sorted({m['credit'] for f, m in media.items() if f in used and m.get('credit')})
    if any(has_register_image(b) for c in doc['chapters'] for b in c['beats']):
        keys = sorted(set(keys) | {'gro'})
    if any('-register/' in i['file'] for c in doc['chapters'] for b in c['beats'] for i in register_page_images(b)):
        keys = sorted(set(keys) | {'nli'})
    payload = dict(doc, media=media, foot='', credits={k: credits.credit_block(k) for k in keys})
    if events is not None:
        payload['sources'] = page_sources(doc, events)
        titles = {e['id']: e['title'] for e in events if e['type'] == 'family'}
        ex = explore_block(doc)
        for d in ex['destinations']:
            if d['type'] == 'family' and not d['label']:
                eid = next(b['evidence']['events'][0] for c in doc['chapters'] for b in c['beats'] if b['id'] == d['beats'][0])
                d['label'] = re.sub(r'\s+(family|families)$', '', re.sub(r'^The ', '', titles.get(eid, '')))
        payload['explore'] = ex
    if outline:
        payload['outline'] = outline
        payload['outline_credit'] = bt.build.BOUNDARY_CREDIT
    data = json.dumps(payload, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    return data


def render_page(doc, found, outline=None, events=None):
    """A self-contained story page: the player with the story inlined. Used by tests and for previewing one
    story from a folder. The published site uses write_page instead (one shared player, one data file per
    townland). Pure: the same inputs give the same bytes."""
    data = render_data(doc, found, outline, events)
    html = (ROOT / 'engine' / 'story.html').read_text(encoding='utf-8')
    return html.replace('<!--STORY_DATA-->', '<script>window.STORY_DATA=' + data + ';</script>')


def render_data(doc, found, outline=None, events=None):
    """The story data one townland's page needs, as JSON text. Pure."""
    return _payload(doc, found, outline, events)


def copy_player():
    """Copy the one shared player, unchanged, from engine/story.html to docs/story.html. Returns True if it changed."""
    src, target = ROOT / 'engine' / 'story.html', ROOT / 'docs' / 'story.html'
    if target.is_file() and target.read_bytes() == src.read_bytes():
        return False
    shutil.copyfile(src, target)
    return True


def has_register_image(b):
    """Whether a beat's panel, or a record its list opens, shows a civil register page."""
    return any('sources/civil-registers/' in i['file'] for i in register_page_images(b))


def register_page_images(b):
    """The register images of a beat's panel and of the records its list opens."""
    t = b.get('transcript') or {}
    return list(t.get('images') or ()) + [i for r in t.get('rows') or () for i in (r.get('record') or {}).get('images') or ()]


def write_page(name, doc, found, events=None):
    """Write one townland's story data to docs/data/<name>.js, which the shared player (docs/story.html, copied
    from engine/story.html) loads for story.html?t=<name>, and the overlay. Media is never copied: the page reads it from docs/media/. Returns the data file written."""
    place_file = bt.build.case_dir(name, ROOT) / 'place.json'
    place = json.loads(place_file.read_text(encoding='utf-8')) if place_file.is_file() else {}
    outline = bt.build.load_outlines().get(str(place.get('logainm_id', '')))
    copy_player()
    dest = ROOT / 'docs' / 'data' / (name + '.js')
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text('window.STORY_DATA=' + render_data(doc, found, outline, events) + ';\n', encoding='utf-8')
    ov = load_overlay(name)
    if ov:
        src = bt.build.case_dir(name, ROOT) / 'overlay' / ov['file']
        target = ROOT / 'docs' / name / 'overlay' / ov['file']
        if not (target.is_file() and target.read_bytes() == src.read_bytes()):
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, target)
    return dest


def family_inputs(base, name, today=None, display=None):
    """The families of a case for the story (tools/story_families.py): names for the milestone captions, one thread
    for each told family, and the threads the lean-back run tells."""
    found = sf.threads(base, name)
    reg = sf.register_event(name, today or datetime.date.today(), display or name.title())
    civil = cs.events_for(name, today or datetime.date.today())
    return {'names': sf.names(base), 'threads': found, 'highlights': sf.highlights(found, base) if found else [],
            'register': reg, 'civil': civil, 'written': sf.written(base), 'civil_summary': cs.summary_event(name, civil, display or name.title())}


def join_civil(threads, civil_events, labels=None, slug=None):
    """Give the families of a townland their civil events and widen where each family appears to take them in.
    A surname that appears only in the civil records is a family too (a family is a surname, DECISIONS.md 2026-11-25):
    with `labels` and `slug` it gets its own thread, as a surname known only from the parish register does. A surname
    is grouped only through rows of the dictionary. Returns (left, added): the (id, reason) of the events no
    family can tell, and how many families the civil records added. Every family thread takes the civil events of its
    surname, whether told by the records alone or captioned by the user."""
    attached, left = cs.attach(threads, civil_events)
    added = 0
    if labels is not None and slug and left:
        by_id = {e['id']: e for e in civil_events}
        groups = {}
        for eid, _why in left:
            groups.setdefault(by_id[eid]['civil']['family_key'], []).append(by_id[eid])
        nxt = 1 + max([int(t['id'].rsplit(':', 1)[1]) for t in threads] or [0])
        for k in sorted(groups, key=lambda x: (min(e['civil']['year'] for e in groups[x]), x)):
            evs = groups[k]
            label = labels(evs[0]['civil']['surname'])
            t = sf.register_thread(slug, nxt, label, labels.spellings_of(label) | {k}, [e['civil']['year'] for e in evs])
            t['key'] = 'family-' + t['id'].rsplit(':', 1)[1]
            t['civil'] = list(evs)
            nxt += 1
            added += 1
            threads.append(t)
        left = []
    for t in threads:
        years = [e['civil']['year'] for e in t.get('civil', [])]
        if years:
            sf.add_register_years(t, years)
    return left, added


def threads_with_register(name, today=None):
    """The case's family threads as the build makes them: from the records, then the register's families.
    Returns (threads, how many families the register added)."""
    base = bt.build.case_dir(name, ROOT)
    found = sf.threads(base, name)
    added = 0
    if found and any(x.get('auto') for x in found):
        baps = [e for e in bt.events_for(name, today or datetime.date.today())['events'] if e['type'] in ('baptism', 'marriage')]
        added = register_families(found, baps, sf.names(base)['labels'], name)
    added += join_civil(found, cs.events_for(name, today or datetime.date.today()), sf.names(base)['labels'], name)[1]
    if any(x.get('auto') for x in found) and any(not x.get('auto') for x in found):
        added = len(found) - sf.names(base)['families']     # as in generate: the title counts the families told
    return found, added


def thread_events(name, today=None, display=None):
    reg = sf.register_event(name, today or datetime.date.today(), display or name.title())
    found, _ = threads_with_register(name, today)
    summary = cs.summary_event(name, cs.events_for(name, today or datetime.date.today()), display or name.title())
    return [e for t in found for e in t['events'] + [v for v in (t.get('presence'), t.get('valuation')) if v] + t.get('civil', [])] + ([reg] if reg else []) + ([summary] if summary else [])


def census_files_by_year(rows):
    """The census form images of a case, by census year, each year's pages in page order (file name order)."""
    out = {}
    for r in sorted((r for r in rows if r.get('scope') == 'census'), key=lambda r: r['file']):
        out.setdefault(r['year'], []).append(r['file'])
    return out


def census_rows(base):
    """The people of each return as attached to the case (records/census.json), by year. Read only."""
    return bt.read_census(base)


def source_events(name, today=None, events=None):
    """The household events a case's census explorations cite."""
    events = bt.events_for(name, today)['events'] if events is None else events
    rows = census_rows(bt.build.case_dir(name, ROOT))
    return [h for e in events if e['type'] == 'census' and e['date']['label'] in sd.CENSUS_EXPLORATIONS
            for h in sd.household_events(name, e, rows.get(e['date']['label']))]


def collect(name, today):
    """Gather everything `generate` needs for one case, reading files and writing none.
    Returns (inputs, problems). `inputs` is None when the case cannot be built, and `problems` says why.
    The survey in tools/story_report.py uses this too, so it predicts exactly what a build does."""
    base = bt.build.case_dir(name, ROOT)
    if not ((base / 'townland.json').is_file() or (base / 'place.json').is_file()):
        return None, [name + ': no townland.json or place.json, not built.']
    found, _background, by_event, unplaced = bt.media_items(name)
    if found['errors']:
        return None, [name + ': media problems, story not built:'] + ['  ' + e for e in found['errors']]
    feed = bt.events_for(name, today)
    place_file = base / 'place.json'
    place = json.loads(place_file.read_text(encoding='utf-8')) if place_file.is_file() else {}
    display = feed['town'].get('name', name.title())
    header = sorted([r for r in found['rows'] if r.get('scope') == 'townland'], key=lambda r: int(r.get('slot') or 0))
    known = {e['id'] for e in feed['events']}
    notes = [name + ': media.csv names an event that does not exist, no photo beat: ' + event_id
             for event_id in sorted(set(by_event) - known)]
    inputs = {
        'found': found, 'feed': feed, 'display': display, 'place': place, 'notes': notes,
        'args': (display, name, place, feed['events'], by_event, header, today,
                 [r for r in found['rows'] if r['file'] in unplaced and r.get('scope') == 'family'],
                 [r['file'] for r in found['rows'] if r.get('scope') == 'parish'],
                 [r['file'] for r in found['rows'] if r.get('scope') == 'griffiths'], family_inputs(base, name, today, display),
                 census_files_by_year(found['rows']), census_rows(base)),
    }
    return inputs, []


def build_story(name, today=None, only_story=False, written=None):
    """Build one case. Never raises: a failure is printed and returns 1. With `only_story` a case
    that has no story writes nothing. `written` is an optional list that receives the paths written."""
    try:
        return _build(name, today or datetime.date.today(), only_story, written if written is not None else [])
    except Exception as e:
        print(f'{name}: story not built. {type(e).__name__}: {e}')
        return 1


def _build(name, today, only_story, written):
    base = bt.build.case_dir(name, ROOT)
    inputs, problems = collect(name, today)
    if inputs is None:
        print('\n'.join(problems))
        return 1
    found, feed = inputs['found'], inputs['feed']
    for line in inputs['notes']:
        print(line)
    try:
        doc, refused = generate(*inputs['args'])
    except ValueError as e:
        print(name + ': story not built. ' + str(e))
        return 1
    if only_story and doc.get('note'):
        print(name + ': no story, nothing written. ' + doc['note'])
        return 0
    (base / 'records').mkdir(parents=True, exist_ok=True)
    out = base / 'records' / 'story.json'
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    written.append(str(out.relative_to(ROOT)))
    beats = [b for c in doc['chapters'] for b in c['beats']]
    counts = {}
    for b in beats:
        counts[b['kind']] = counts.get(b['kind'], 0) + 1
    print(name + ': story built, ' + str(len(beats)) + ' beats (' +
          ', '.join(f'{n} {k}' for k, n in sorted(counts.items())) + ').')
    if doc.get('note'):
        print('  ' + doc['note'])
    place = inputs['args'][2]
    if _num(place.get('latitude')) is None or _num(place.get('longitude')) is None:
        print('  no usable coordinates, so no page was built.')
    else:
        written.append(str(write_page(name, doc, found, feed['events'] + source_events(name, today, feed['events']) + [e for t in (inputs['args'][10] if len(inputs['args']) > 10 else {}).get('threads', []) for e in t['events'] + [v for v in (t.get('presence'), t.get('valuation')) if v] + t.get('civil', [])] + [r for r in [(inputs['args'][10] if len(inputs['args']) > 10 else {}).get('register'), (inputs['args'][10] if len(inputs['args']) > 10 else {}).get('civil_summary')] if r]).relative_to(ROOT)))
    for row_id, why in refused + [(r, w) for r, w in feed['skipped']]:
        print('  left out ' + row_id + ': ' + why)
    # neither list fails the build: they are for the author to read, apart from the evidence checks above
    threads = (inputs['args'][10] if len(inputs['args']) > 10 else {}).get('threads', [])
    by_id = {e['id']: e for e in feed['events'] + [e for t in threads for e in t['events']]}
    for line in sc.review_flags(doc, threads, by_id):
        print(f'  for review, {name}: {line}')
    for line in cq.warnings(doc):
        print(f'  caption warning, {name}: {line}')
    return 0


# ---------------------------------------------------------------- committed files

TOP_KEYS = ('schema', 'townland', 'slug', 'generated_by', 'title', 'span', 'chapters')


def check_document(doc, events, families=0):
    """Problems with one committed story.json, given the case's current events. Empty means it
    passes: schema, unique ids, beats in time order, evidence ids that exist, no dashes, no source talk,
    hedges or loose numbers, "possibly" only on possible beats, and the thin case rule."""
    problems = []
    if not isinstance(doc, dict):
        return ['not a JSON object']
    if doc.get('schema') != SCHEMA:
        problems.append(f'schema is {doc.get("schema")!r}, expected {SCHEMA}')
    problems += [f'missing {k}' for k in TOP_KEYS if k not in doc]
    beats = []
    for c in doc.get('chapters') or []:
        if not c.get('beats'):
            problems.append('empty chapter ' + str(c.get('id')))
        beats += c.get('beats') or []
    if not beats:
        return problems + ['no beats']
    ids = [b.get('id') for b in beats]
    problems += ['duplicate beat id ' + i for i in sorted({i for i in ids if ids.count(i) > 1})]
    tracks = {}
    for b in beats:      # the townland's moments run in time order, and so do the moments of each family (each rewinds)
        tracks.setdefault((b.get('thread') or {}).get('id', ''), []).append((b.get('time') or {}).get('sort', ''))
    for t, sorts in tracks.items():
        if sorts != sorted(sorts):
            problems.append('beats are not in time order' + (f' in thread {t}' if t else ''))
    by_id = {e['id']: e for e in events}
    years = {int(b['time']['sort'][:4]) for b in beats
             if b.get('kind') == 'photo' and (b.get('evidence') or {}).get('basis') == 'dated_photograph'} | {families}
    for b in beats:
        problems += [f"{b.get('id', '?')}: {p}" for p in
                     check_beat(b, by_id, set(by_id), years if b.get('kind') == 'title' else ())]
    if not enough_for_story([e for e in events if e.get('type') != 'household']):
        if len(beats) > 1:
            problems.append('a case with no story may hold only the title beat')
        if not doc.get('note'):
            problems.append('a case with no story needs its note')
    return problems


def check_repo(today=None):
    """Called by tools/validate.py: check every committed story.json."""
    today = today or datetime.date.today()
    problems = []
    for path in sorted(list((ROOT / 'townlands').glob('*/records/story.json')) + list((ROOT / 'settlements').glob('*/records/story.json'))):
        name = path.parent.parent.name
        try:
            doc = json.loads(path.read_text(encoding='utf-8'))
            events = bt.events_for(name, today)['events']
            events = events + thread_events(name, today) + source_events(name, today, events)
            families = sf.names(bt.build.case_dir(name, ROOT))['families'] + threads_with_register(name, today)[1]
        except (ValueError, OSError) as e:
            problems.append(f'{name}: story.json cannot be checked: {e}')
            continue
        problems += [f'{name}: story.json: {p}' for p in check_document(doc, events, families)]
    return problems


def all_cases():
    return sorted(p.name for p in list((ROOT / 'townlands').iterdir()) + (list((ROOT / 'settlements').iterdir()) if (ROOT / 'settlements').is_dir() else [])
                  if p.is_dir() and ((p / 'townland.json').is_file() or (p / 'place.json').is_file()))


def main(argv):
    if len(argv) != 2 or (argv[1].startswith('-') and argv[1] != '--all'):
        sys.exit(__doc__)
    if argv[1] != '--all':
        return build_story(argv[1])
    try:
        from tools import story_report as dr
    except ImportError:
        import story_report as dr
    today = datetime.date.today()
    names, files, codes = all_cases(), {}, []
    for n in names:
        got = []
        codes.append(build_story(n, today, only_story=True, written=got))
        files[n] = got
    dr.report(names, today, files)       # one row per case, a summary, and the CSV
    return max(codes or [0])


if __name__ == '__main__':
    sys.exit(main(sys.argv))
