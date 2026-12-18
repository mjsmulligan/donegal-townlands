"""Add new source images to their collection sheets: python tools/media_scan.py [--dry-run]

Drop an image into its collection folder, docs/media/sources/<collection>/, then run this. For every image there
that has no row in the folder's media.csv it works out the row from the folder's source.json and the file name:

    scope, source text, credit    from source.json
    reference, caption, alt       from the templates in source.json, filled in from the file name
    townlands                     from the file name

source.json gives a `filename` pattern (a regular expression with named groups) and the templates. In a template
{name} is the group as written, {Name} is it with hyphens as spaces and capitals, and {name_number} is a numeric
group without its leading zeros. The `townlands` group lists townland slugs joined by +, for example
griffiths-donegal-p095-birchill+corveen+cullionboy.jpg.

An image whose name does not fit the pattern, or that names no existing townland, is reported and left alone, so
nothing is guessed. The scan only ever appends rows to a collection's media.csv. It never moves, renames,
resizes or deletes an image. Collections with no `filename` pattern (the census forms, which have their own tool
tools/census_form_images.py) are skipped. Specified in docs/MEDIA_SPEC.md.

Standard library only.
"""
import csv
import pathlib
import re
import sys

try:
    from tools import media
except ImportError:                  # run as a script from tools/
    import media

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE_COLUMNS = ['file', 'caption', 'alt', 'reference', 'date', 'townlands']
TEMPLATES = ('caption', 'alt', 'reference')


def fields(match):
    """The template values for a matched file name: {key}, {Key} and {key_number} for each group."""
    out = {}
    for key, value in match.groupdict().items():
        if value is None:
            continue
        out[key] = value
        out[key.capitalize()] = value.replace('-', ' ').title()
        if value.isdigit():
            out[key + '_number'] = str(int(value))
    return out


def describe(name, profile, root):
    """(row, problem) for one image file name. Exactly one of them is None."""
    match = re.match(profile['filename'], name)
    if not match:
        return None, 'the file name does not fit the pattern in source.json'
    values = fields(match)
    slugs = [t for t in (match.groupdict().get('townlands') or '').split('+') if t]
    if not slugs:
        return None, 'the file name names no townland (add it after the page, joined by +)'
    unknown = [t for t in slugs if not (pathlib.Path(root) / 'townlands' / t).is_dir()]
    if unknown:
        return None, 'unknown townland ' + ', '.join(unknown)
    row = {'file': name, 'townlands': ';'.join(slugs)}
    for key in TEMPLATES:
        template = profile.get(key, '')
        try:
            row[key] = template.format(**values)
        except KeyError as exc:
            return None, key + ' template uses ' + str(exc) + ', which the file name does not give'
    if not row.get('caption'):
        return None, 'source.json has no caption template'
    return row, None


def append_rows(sheet, rows):
    """Append rows to a collection sheet, creating it (and keeping its own columns) when needed."""
    sheet = pathlib.Path(sheet)
    if sheet.is_file():
        header = media.read_sheet(sheet)[0]
        text = sheet.read_text(encoding='utf-8-sig')
        if text and not text.endswith('\n'):
            sheet.write_text(text + '\n', encoding='utf-8')
        mode = 'a'
    else:
        header, mode = list(BASE_COLUMNS), 'w'
    with sheet.open(mode, encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=header, lineterminator='\n', extrasaction='ignore', restval='')
        if mode == 'w':
            writer.writeheader()
        writer.writerows(rows)


def scan(root, dry_run=False):
    """Scan every collection. Returns (added, problems, skipped): added is [(collection, row)], problems is
    [(collection, file, reason)], skipped is the collections that have no filename pattern."""
    root = pathlib.Path(root)
    library = root / media.LIBRARY
    added, problems, skipped = [], [], []
    for name, folder in media.collections(library):
        profile, bad = media.read_profile(folder)
        if bad:
            problems += [(name, 'source.json', b) for b in bad]
            continue
        if not profile.get('filename'):
            skipped.append(name)
            continue
        sheet = folder / 'media.csv'
        listed = {r.get('file', '') for _, r in media.read_sheet(sheet)[1]} if sheet.is_file() else set()
        new = []
        for file in media.image_files(folder):
            if '/' in file or file in listed:
                continue
            row, reason = describe(file, profile, root)
            if row:
                new.append(row)
            else:
                problems.append((name, file, reason))
        if new and not dry_run:
            append_rows(sheet, new)
        added += [(name, r) for r in new]
    return added, problems, skipped


def main(argv):
    dry = '--dry-run' in argv
    added, problems, skipped = scan(ROOT, dry)
    for name, row in added:
        print(('would add ' if dry else 'added ') + 'sources/' + name + '/' + row['file'] + ' for ' + row['townlands'])
        print('    ' + row['caption'])
    for name, file, reason in problems:
        print('not added: sources/' + name + '/' + file + ': ' + reason)
    for name in skipped:
        print('skipped sources/' + name + ': no filename pattern in source.json')
    if not added and not problems:
        print('nothing new in the source collections')
    if added and not dry:
        towns = sorted({t for _, r in added for t in r['townlands'].split(';')})
        print('Rebuild the stories that show them: ' + ' && '.join('python tools/build_story.py ' + t for t in towns))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
