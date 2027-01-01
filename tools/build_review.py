"""Build the Credits page (docs/credits.html) and the read-only review pages (docs/review/).

    python tools/build_review.py        (also run by tools/build.py)

The review pages are a verification view over the source CSVs: every row, in file order, PER_PAGE rows
to a page, whether or not it has a townland. Nothing is stored here that is not in the source files.
To add a collection, add one entry to COLLECTIONS and a function that turns its rows into records.
A record is a dict: id, ref, image (path in docs/media/, or None), credit (key in tools/credits.py),
link (the custodian's page, or ''), text (list of lines as read), normalised (list of (label, value)),
townlands (list of text), flags (list of text), notes (list of text), who (names, date and townlands for
matching), reasoning (list of recorded text) and linked (recorded links to other rows). Standard library only.
"""
import csv, html, json, pathlib
try:
    from tools import credits, civil_story, review_evidence as ev
except ImportError:
    import credits, civil_story, review_evidence as ev

ROOT = pathlib.Path(__file__).resolve().parent.parent
PER_PAGE = 50
NLI = 'data/source/nli_parish/'


def rows(path, root):
    with open(root / path, encoding='utf-8-sig', newline='') as h:
        return list(csv.DictReader(h))


def pairs(row, columns):
    """(label, value) for each named column that has a value."""
    return [(c.replace('_', ' '), row[c].strip()) for c in columns if (row.get(c) or '').strip()]


def register(parish, kind, root):
    raw = rows(f'{NLI}{parish}/raw/{parish}_{kind}s_raw.csv', root)
    norm = {r['row_id']: r for r in rows(f'{NLI}{parish}/normalised/{parish}_{kind}s_normalised.csv', root)}
    bases = {}
    folder = root / NLI / parish / 'normalised'
    for name, idcol in (('overrides.csv', 'row_id'), ('links.csv', None)):
        if idcol and (folder / name).is_file():
            for o in rows(f'{NLI}{parish}/normalised/{name}', root):
                bases.setdefault(o[idcol], []).extend(v.strip() for v in o['basis'].split('||') if v.strip())
    linked = {}
    if (folder / 'links.csv').is_file():
        for o in rows(f'{NLI}{parish}/normalised/links.csv', root):
            for a, b in ((o['anchor_row_id'], o['linked_row_id']), (o['linked_row_id'], o['anchor_row_id'])):
                linked.setdefault(a, []).append((b, o['relationship'].replace('_', ' '), o['basis'], o['confidence']))
    out = []
    for r in raw:
        n = norm.get(r['row_id'], {})
        best = (r.get('resolved_reading') or '').strip() or (r.get('reading_1') or '').strip()
        towns, asread = [], []
        for prefix, label in (('', ''), ('groom_', 'groom'), ('bride_', 'bride'),
                              ('groom_parents_', "groom's parents"), ('bride_parents_', "bride's parents")):
            name = (n.get(prefix + 'townland') or '').strip()
            if name:
                towns.append(f'{label}: {name}' if label else name)
            written = (n.get(prefix + ('residence_as_written' if prefix else 'townland_as_written')) or
                       n.get(prefix + 'residence_as_written') or '').strip()
            if written:
                asread.append((f'{label} residence'.strip() if label else 'residence', written))
        flags = []
        if r.get('status') in ('disputed', 'unresolved'):
            flags.append('Reading not settled')
        if (n.get('doubtful_fields') or '').strip():
            flags.append('Doubtful: ' + n['doubtful_fields'])
        elif '[?]' in best:
            flags.append('Doubtful reading marked [?]')
        image = f"sources/{parish}-register/{kind}-{r['row_id'].lower()}.jpg"
        fields = [c for c in n if c not in ('row_id', 'page', 'record_no', 'logainm_id', 'raw_status', 'confidence',
                                            'rules_applied', 'doubtful_fields', 'open_points', 'annotations')
                  and not c.endswith(('townland', '_logainm_id', 'townland_status', 'as_written'))]
        notes = [v for v in (n.get('annotations'), r.get('comment')) if v]
        still_open = [f"Still open, {o['what']}: {o['a']} or {o['b']}" for o in json.loads(n.get('open_points') or '[]')]
        reasoning = [v for v in (r.get('resolution_note'),) if v] + still_open + bases.get(r['row_id'], [])
        ids = {}
        for prefix in ('', 'groom_', 'bride_'):
            if (n.get(prefix + 'logainm_id') or '').strip():
                ids[n[prefix + 'logainm_id']] = n.get(prefix + 'townland', '')
        date = n.get('birth_date_iso') or n.get('date_iso') or ''
        who = {'kind': kind, 'date': date, 'year': ev.number(date[:4]), 'towns': ids,
               'child': n.get('child_forename', ''), 'father': n.get('father_forename', ''),
               'fsur': n.get('father_surname') or n.get('child_surname', ''), 'mother': n.get('mother_forename', ''),
               'msur': n.get('mother_surname', ''), 'groom': n.get('groom_forename', ''),
               'gsur': n.get('groom_surname', ''), 'bride': n.get('bride_forename', ''), 'bsur': n.get('bride_surname', '')}
        out.append({'id': r['row_id'], 'ref': f"Register page {r['page']}, entry {r['record_no']}",
                    'image': image if (root / 'docs' / 'media' / image).is_file() else None, 'credit': 'nli',
                    'link': r.get('image_url', ''), 'text': [p.strip() for p in best.split('|')],
                    'normalised': pairs(n, fields) + asread, 'townlands': towns, 'flags': flags, 'notes': notes, 'who': who, 'reasoning': reasoning,
                    'linked': linked.get(r['row_id'], [])})
    return out


def civil_people(kind, r, obs):
    """The names, date and townlands of one civil row, for matching (tools/review_evidence.py)."""
    date = next((o['event_date_iso'] for o in obs if o['event_date_iso']), '')
    who = {'kind': kind, 'date': date, 'year': ev.number(date[:4]),
           'towns': {o['logainm_id']: o['townland'] for o in obs if o['townland']}}
    if kind == 'birth':
        child, father, mother = (ev.split_name(r.get(c)) for c in ('child_name', 'father_name', 'mother_name'))
        who.update(child=child[0], father=father[0], fsur=child[1] or father[1], mother=mother[0],
                   msur=mother[2] or ('' if mother[1] == (child[1] or father[1]) else mother[1]))
    elif kind == 'marriage':
        groom, bride = ev.split_name(r.get('groom_name')), ev.split_name(r.get('bride_name'))
        who.update(groom=groom[0], gsur=groom[1], bride=bride[0], bsur=bride[1])
    else:
        name = ev.split_name(r.get('name'))
        who.update(forename=name[0], surname=name[1], age=ev.number(r.get('age')))
    return who


def civil(kind, root):
    source = rows(f'data/source/civil_records/{kind}s.csv', root)
    seen = {}
    for o in rows('data/processed/civil_records/observations.csv', root):
        seen.setdefault(o['row_id'], []).append(o)
    hidden = ('row_id', 'record_type', 'previous_row_id', 'image_id', 'page_no', 'entry_no', 'source_url',
              'provenance', 'batch_id', 'comment')
    out = []
    for r in source:
        obs = seen.get(r['row_id'], [])
        norm, towns, notes = [], [], []
        for o in obs:
            name = ' '.join(v for v in (o['forename'], o['family_label'] or o['surname_as_recorded']) if v)
            if name:
                norm.append((o['role'].replace('_', ' '), name))
            if o['event_date_iso'] and ('date', o['event_date_iso']) not in norm:
                norm.append(('date', o['event_date_iso']))
            if o['townland']:
                town = o['townland'] + (f" (written {o['place_as_written']})" if o['place_as_written'] != o['townland'] else '')
                if town not in towns:
                    towns.append(town)
            elif o['place_as_written']:
                note = f"Place not matched to a townland: {o['place_as_written']} ({o['place_status']})"
                if note not in notes:
                    notes.append(note)
        flags = []
        if r['provenance'] != 'image_read':
            flags.append('Not read from an image: ' + r['provenance'].replace('_', ' '))
        if any('[?]' in v for c, v in r.items() if c != 'comment'):
            flags.append('Doubtful reading marked [?]')
        who = civil_people(kind, r, obs)
        images = civil_story.register_images([r]) if root == civil_story.ROOT else []
        ref = ', '.join(f'{a} {r[c]}' for a, c in (('Image', 'image_id'), ('entry', 'entry_no')) if r.get(c))
        out.append({'id': r['row_id'], 'ref': ref or 'No register reference',
                    'image': images[0]['file'] if images else None, 'credit': 'gro', 'link': r.get('source_url', ''),
                    'text': [f'{a}: {b}' for a, b in pairs(r, [c for c in r if c not in hidden])],
                    'normalised': norm, 'townlands': towns, 'flags': flags,
                    'notes': notes, 'who': who, 'reasoning': [r['comment']] if r.get('comment') else [], 'linked': []})
    return out


COLLECTIONS = [
    # slug, group on the Credits page, title, holder, description, records(root)
    ('tawnawilly-baptisms', 'Catholic parish registers', 'Tawnawilly baptisms', 'National Library of Ireland',
     "The project's transcription of the Tawnawilly (Raphoe) baptism register.", lambda root: register('tawnawilly', 'baptism', root)),
    ('tawnawilly-marriages', 'Catholic parish registers', 'Tawnawilly marriages', 'National Library of Ireland',
     "The project's transcription of the Tawnawilly (Raphoe) marriage register.", lambda root: register('tawnawilly', 'marriage', root)),
    ('drumhome-baptisms', 'Catholic parish registers', 'Drumhome baptisms', 'National Library of Ireland',
     "The project's transcription of the Drumhome (Raphoe) baptism register. No images are held here.", lambda root: register('drumhome', 'baptism', root)),
    ('drumhome-marriages', 'Catholic parish registers', 'Drumhome marriages', 'National Library of Ireland',
     "The project's transcription of the Drumhome (Raphoe) marriage register. No images are held here.", lambda root: register('drumhome', 'marriage', root)),
    ('civil-births', 'Civil registration', 'Civil births', 'General Register Office',
     'Birth register entries recorded by the project.', lambda root: civil('birth', root)),
    ('civil-marriages', 'Civil registration', 'Civil marriages', 'General Register Office',
     'Marriage register entries recorded by the project.', lambda root: civil('marriage', root)),
    ('civil-deaths', 'Civil registration', 'Civil deaths', 'General Register Office',
     'Death register entries recorded by the project.', lambda root: civil('death', root)),
]

STYLE = """:root{color-scheme:light}*{box-sizing:border-box}
body{margin:0 auto;max-width:1100px;padding:16px;background:#f7f6f1;color:#23261f;font:16px/1.5 system-ui,sans-serif}
a{color:#2f5d46;overflow-wrap:anywhere}h1{font-size:1.6rem;margin:.4rem 0}h2{font-size:1.2rem;margin:1.6rem 0 .4rem}h3{font-size:1rem;margin:0}
.rec{background:#fff;border:1px solid #d9dcd2;border-radius:8px;padding:12px;margin:12px 0;display:grid;gap:12px;grid-template-columns:minmax(0,1fr)}
@media(min-width:760px){.rec{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}.rec>header{grid-column:1/-1}}
.ev{grid-column:1/-1;border-top:1px solid #d9dcd2;padding-top:8px}.ev h4{margin:.6rem 0 .2rem}.ev p{margin:.2rem 0}.ev ul{margin:0;padding-left:1.2rem}
.rec:target{outline:3px solid #2f5d46}.rec img{width:100%;height:auto;border:1px solid #d9dcd2}
.tag{display:inline-block;font-size:.8rem;border-radius:4px;padding:1px 8px;margin:2px 4px 2px 0;background:#e3eee7}
.tag.no{background:#e4e6ee}.tag.flag{background:#fbe9a8}
dl{display:grid;grid-template-columns:auto 1fr;gap:0 12px;margin:.3rem 0;align-content:start}dt{color:#55594e}dd{margin:0}.read p{margin:0}.small{font-size:.85rem;color:#55594e}
nav{display:flex;flex-wrap:wrap;gap:12px;margin:12px 0}"""


def e(text):
    return html.escape(str(text), quote=True)


def page(title, body):
    return ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f'<title>{e(title)}</title>\n<style>{STYLE}</style>\n</head>\n<body>\n{body}\n</body>\n</html>\n')


def evidence(record):
    """The evidence panel of one record."""
    found = record['evidence']
    out = f'<section class="ev"><h3>Evidence</h3><p>{e(found["summary"])}</p>'
    if record['reasoning']:
        out += '<h4>Reasoning recorded</h4>' + ''.join(f'<p>{e(t)}</p>' for t in record['reasoning'])
    items = [f'<li>Recorded link, {e(what)} ({e(sure)}): <a href="{e(slug)}.html#{e(i)}">{e(i)}</a>. {e(basis)}</li>'
             for i, what, basis, sure, slug in record['linked']]
    items += [f'<li>{e(what)}: <a href="{slug}.html#{e(i)}">{e(i)}</a>. {e(text)}</li>'
              for what, slug, i, text in found['records']]
    if items:
        out += f'<h4>Related records</h4><ul>{"".join(items)}</ul>'
    if found['census']:
        out += '<h4>Census</h4><ul>' + ''.join(f'<li>{e(t)}</li>' for t in found['census']) + '</ul>'
    if found['names']:
        out += '<h4>Surnames</h4><ul>' + ''.join(f'<li>{e(t)}</li>' for t in found['names']) + '</ul>'
    return out + '</section>'


def card(record, shared):
    r = record
    tags = [f'<span class="tag">Townland: {e(t)}</span>' for t in r['townlands']] or \
           ['<span class="tag no">No townland recorded</span>']
    tags += [f'<span class="tag flag">{e(f)}</span>' for f in r['flags']]
    link = f'<a href="{e(r["link"])}" target="_blank" rel="noopener">Open the full register page on the National Library of Ireland site</a>' if r['link'] else ''
    if r['image']:
        src = '../media/' + r['image']
        short = credits.CREDITS[r['credit']]['short']
        figure = (f'<a href="{e(src)}" target="_blank"><img loading="lazy" src="{e(src)}" alt="Register image for {e(r["id"])}"></a>'
                  f'<p>{link}</p><p class="small"><a href="../credits.html#{r["credit"]}">{e(short)}</a></p>')
        if shared:
            figure += '<p class="small">Same image: ' + ', '.join(e(i) for i in shared) + '</p>'
    else:
        figure = f'<p class="small">No image held. {link}</p>'
    norm = ''.join(f'<dt>{e(a)}</dt><dd>{e(b)}</dd>' for a, b in r['normalised'])
    notes = ''.join(f'<p class="small">{e(n)}</p>' for n in r['notes'])
    return (f'<article class="rec" id="{e(r["id"])}"><header><h3><a href="#{e(r["id"])}">{e(r["id"])}</a></h3>'
            f'<div class="small">{e(r["ref"])}</div>{"".join(tags)}</header>\n<div>{figure}</div>\n<div>'
            '<div class="read"><h3>As transcribed</h3>' + ''.join(f'<p>{e(t)}</p>' for t in r['text']) + '</div>'
            + (f'<h3>Normalised</h3><dl>{norm}</dl>' if norm else '')
            + (f'<details><summary>Notes</summary>{notes}</details>' if notes else '') + '</div>' + evidence(r) + '</article>\n')


def nav(slug, number, total):
    links = ['<a href="../credits.html">Credits</a>', f'<a href="{slug}.html">Contents</a>']
    if number > 1:
        links.append(f'<a href="{slug}-{number - 1}.html">Previous</a>')
    links.append(f'<span>Page {number} of {total}</span>')
    if number < total:
        links.append(f'<a href="{slug}-{number + 1}.html">Next</a>')
    return '<nav>' + ''.join(links) + '</nav>'


def collection_pages(slug, title, records):
    """{file name: html} for one collection: the contents page and its record pages."""
    chunks = [records[i:i + PER_PAGE] for i in range(0, len(records), PER_PAGE)]
    images = {}
    for r in records:
        if r['image']:
            images.setdefault(r['image'], []).append(r['id'])
    files, where, listing = {}, {}, []
    for number, chunk in enumerate(chunks, 1):
        name = f'{slug}-{number}.html'
        top = nav(slug, number, len(chunks))
        cards = ''.join(card(r, [i for i in images.get(r['image'], []) if i != r['id']]) for r in chunk)
        files[name] = page(f'{title}, page {number}', f'{top}<h1>{e(title)}</h1>\n{cards}{top}')
        where.update({r['id']: name for r in chunk})
        listing.append(f'<li><a href="{name}">Page {number}</a>: {e(chunk[0]["id"])} to {e(chunk[-1]["id"])}</li>')

    def jump(label, chosen):
        links = ' '.join(f'<a href="{where[r["id"]]}#{e(r["id"])}">{e(r["id"])}</a>' for r in chosen)
        return f'<details><summary>{label} ({len(chosen)})</summary><p>{links}</p></details>'

    # slug.html#ID goes to whichever page holds the record now, so a saved link survives new rows
    script = ('<script>var id=decodeURIComponent(location.hash.slice(1));var all=' +
              str({k: v for k, v in where.items()}) + ';if(all[id])location.replace(all[id]+"#"+encodeURIComponent(id))</script>')
    files[f'{slug}.html'] = page(title, (
        f'<nav><a href="../credits.html">Credits</a></nav><h1>{e(title)}</h1><p>{len(records)} records, in the order '
        f'they are held, {PER_PAGE} to a page.</p><ul>{"".join(listing)}</ul>'
        + jump('Records with a flag on the reading', [r for r in records if r['flags']])
        + jump('Records with no townland', [r for r in records if not r['townlands']])
        + jump('Records where a related record differs', [r for r in records if r['evidence']['differs']])
        + jump('Records with no related record or census entry', [r for r in records if not r['evidence']['supported']])
        + '<p class="small">Related records and census entries are found by name, date and place. They are support to weigh, not proof.</p>'
        + script))
    return files


def credit(key, title):
    c = credits.CREDITS[key]
    return (f'<h3 id="{key}">{title}</h3><p>{e(c["text"])} <a href="{c["link"]}">{e(c["link_word"])}</a>. '
            f'{e(c["modified"])}</p>')


def credits_page(counts):
    def listing(group):
        items = ''.join(f'<li><a href="review/{slug}.html">{e(title)}</a> ({counts[slug]} records). {e(holder)}. {e(text)}</li>'
                        for slug, g, title, holder, text, _ in COLLECTIONS if g == group)
        return f'<h3>{group}</h3><ul>{items}</ul>'
    return page('Credits, Donegal Townlands', f"""<nav><a href="./">Map</a></nav>
<h1>Credits</h1>
<p>Donegal Townlands explores the history of Barnesmore and its connected communities in County Donegal, townland by townland.</p>
<h2>Sources and collections</h2>
<p>The review pages show the project's current best reading of each record, beside its image where one is held.</p>
{listing('Catholic parish registers')}
{listing('Civil registration')}
<h3>Other sources</h3>
<ul><li>Census of Ireland, 1901, 1911 and 1926. National Archives of Ireland.</li>
<li>Griffith's Valuation, printed pages of the 1850s.</li>
<li>Arran estate rental, 1831, and James Lough's map of Drimmeenan (Druminnin), 1825, National Library of Ireland, MS L 441/14.</li></ul>
<h2>Credits and licences</h2>
{credit('nli', 'National Library of Ireland')}
{credit('gro', 'General Register Office')}
{credit('nai1926', 'National Archives of Ireland, 1926 Census')}
<h3>National Archives of Ireland, 1901 and 1911 Census</h3>
<p>Census returns as supplied by the <a href="https://nationalarchives.ie/collections/search-the-census/">National Archives of Ireland</a>.</p>
<h3>Maps and place names</h3>
<p>Imagery: Esri, Maxar, Earthstar Geographics.</p>
<p>Townland boundaries \u00a9 Tailte \u00c9ireann, CC BY 4.0.</p>
<p>Irish-language placename data by Logainm, Government of Ireland, licensed under CC BY 4.0.</p>
<p>Wire frame traced from James Lough's 1825 map of Drimmeenan (NLI MS L 441/14) by the researcher and fitted to the townland boundary.</p>""")


def build(root=ROOT):
    """{path under docs/: html} for every generated page."""
    every = {slug: records(root) for slug, _, _, _, _, records in COLLECTIONS}
    ev.attach(every, root)
    home = {r['id']: slug for slug, found in every.items() for r in found}
    for found in every.values():
        for r in found:
            r['linked'] = [link + (home[link[0]],) for link in r['linked'] if link[0] in home]
    out, counts = {}, {}
    for slug, _, title, _, _, _ in COLLECTIONS:
        found = every[slug]
        counts[slug] = len(found)
        out.update({'review/' + n: t for n, t in collection_pages(slug, title, found).items()})
    out['credits.html'] = credits_page(counts)
    return out


def write(root=ROOT):
    pages = build(root)
    folder = root / 'docs' / 'review'
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob('*.html'):
        if 'review/' + old.name not in pages:
            old.unlink()
    for name, text in pages.items():
        (root / 'docs' / name).write_text(text, encoding='utf-8')
    print(f'wrote docs/credits.html and {len(pages) - 1} review pages')


if __name__ == '__main__':
    write()
