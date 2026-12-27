"""Our transcriptions of the printed Griffith's Valuation pages: the one place the build reads them from.

data/source/griffiths/printed/<townland>_valuation_page<NNN>.csv holds one row per printed line
(see SCHEMA.md there), and coverage.csv says which townlands are complete. A townland that is not
marked complete is not used, so a part page is never presented as the whole townland.
"""
import csv, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
LANDLORD = 'Earl of Arran'          # listed as occupier of waste and mountain: not a family
INSTITUTIONS = ('Constabulary Force', 'Wesleyan Methodist Society', 'J. & D. McDonnell and Company',
                'Ulster Branch Bank', 'Commissioners of Endowed Schools')


def _read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def _lot(plots):
    """[('4',''), ('5',''), ('6','')] -> '4 to 6'; ('1','a') -> '1a'."""
    labels = [p.replace(';', ', ') + l if p != '-' else '- ' + l for p, l in plots]
    if len(labels) > 2 and all(x.isdigit() for x in labels) and \
            [int(x) for x in labels] == list(range(int(labels[0]), int(labels[0]) + len(labels))):
        return f'{labels[0]} to {labels[-1]}'
    return ', '.join(labels)


def _money(line):
    """A total as printed pounds, shillings and pence; '' when the line prints none."""
    if not line.get('total_l') or line['total_l'] == 'nil':
        return ''
    return f"£{line['total_l']} {line['total_s'] or 0}s {line['total_d'] or 0}d"


def load(slug, root=ROOT):
    """{'parish', 'pages', 'rows': [{'lot', 'occ', 'total', 'nofamily', 'page'}]} for a complete townland, else None.
    Consecutive lines of one occupier under one bracketed total are one row, as the page brackets them.
    Two names printed on one line are one row each."""
    folder = pathlib.Path(root) / 'data' / 'source' / 'griffiths' / 'printed'
    if not (folder / 'coverage.csv').is_file():
        return None
    cover = next((r for r in _read(folder / 'coverage.csv') if r['townland'] == slug), None)
    if not cover or cover['complete'] != 'yes':
        return None
    lines = []
    for page in sorted(folder.glob(f'{slug}_valuation_page*.csv')):
        number = int(page.stem.rsplit('page', 1)[1])
        lines += [dict(r, page=number) for r in _read(page)]
    # A line with no name, in an area group that has named lines, is land those people hold together:
    # its plot is listed on each of their rows, ahead of their own house plot.
    named = {ln.get('area_group') for ln in lines if ln.get('area_group') and ln['occupier_as_printed']}
    shared, top = {}, ''
    for ln in lines:
        if ln['plot_as_printed'] != '-':
            top = ln['plot_as_printed']
        if not ln['occupier_as_printed'] and ln.get('area_group') in named:
            number = top if ln['plot_as_printed'] == '-' else ln['plot_as_printed']
            shared.setdefault(ln['area_group'], []).append((number, ln['letter_as_printed'].strip(' -')))
    rows, last, above, previous = [], None, ('', ''), ''
    for ln in lines:
        number, letter = ln['plot_as_printed'], ln['letter_as_printed'].strip(' -')
        if number == '-' and letter and above[1]:     # 'b' under '1 a' is 1b; after an unlettered plot the dash stays
            number = above[0]
        if number == '-' and not letter:              # a bare dash repeats the plot above
            number = above[0]
        plot = above = (number, letter)
        street = ln.get('street_as_printed')
        if street:      # a town street: the number on it is in the letter column, under one map plot
            house = ln['letter_as_printed'].strip()
            if house == '-':
                house = previous
            elif house.startswith('-'):                  # '-b' under '26a' is 26b
                house = previous.rstrip('abcd') + house[1:]
            previous = house
            plot = (f'{street} {house}', '')
        held = shared.get(ln.get('area_group'), [])
        if held and not ln['occupier_as_printed']:
            continue
        names = [n.strip() for n in ln['occupier_as_printed'].split(';')]
        total = _money(ln) + (' shared' if len(names) > 1 and _money(ln) else '')
        for occ in names:
            key = (occ, ln['total_group'])
            if ln['total_group'] and key == last:
                rows[-1]['plots'].append(plot)
                rows[-1]['total'] = rows[-1]['total'] or total
                continue
            rows.append({'plots': held + [plot], 'occ': occ, 'total': total, 'page': ln['page'],
                         'nofamily': occ in ('', LANDLORD, 'Unoccupied', *INSTITUTIONS) or occ.endswith('lodgers')
                         or ln.get('lessor_as_printed') == '(See Exemptions)'})
            last = key
    for r in rows:
        r['lot'] = _lot(r.pop('plots'))
    return {'parish': cover['parish'], 'pages': cover['pages'], 'rows': rows} if rows else None


def occupiers(slug, root=ROOT):
    """The transcribed rows that name a family's holding."""
    found = load(slug, root)
    return [r for r in found['rows'] if not r['nofamily']] if found else []
