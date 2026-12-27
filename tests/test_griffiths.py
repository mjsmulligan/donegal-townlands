"""Tests for tools/griffiths.py and the transcriptions it reads."""
import csv
from tools import griffiths as gv

FOLDER = gv.ROOT / 'data/source/griffiths/printed'


def pence(townland, column):
    n = 0
    for page in FOLDER.glob(f'{townland}_valuation_page*.csv'):
        for r in gv._read(page):
            l, s, d = (r[f'{column}_{u}'] for u in 'lsd')
            if l and l != 'nil':
                n += int(l) * 240 + int(s or 0) * 12 + int(d or 0)
    return n


def test_totals_add_to_the_printed_page():
    for townland, printed in (('clogher', (112, 14)), ('cullionboy', (93, 7)),
                              ('druminnin', (96, 10)), ('mullanalamphry', (59, 17)),
                              ('birchhill', (89, 5)), ('corveen', (90, 0)),
                              ('tinnycahil', (58, 5)), ('finnabanes', (70, 2)),
                              ('carnbeagh-north', (37, 15)), ('carnbeagh-south', (28, 10)),
                              ('clarcam', (135, 5)), ('craigroe', (63, 15)), ('keeldrum', (74, 15)),
                              ('spierstown', (71, 15)), ('drumbarren', (36, 0)), ('clardrumbarren', (51, 0)),
                              ('clardrumnagahan', (27, 0)), ('clarlougheask', (103, 14)),
                              ('drumnagahan', (45, 5)), ('keadew-lower', (35, 15)),
                              ('meenabrock', (7, 5)), ('keadew-upper', (50, 15)), ('clarcarricknagun', (79, 13)),
                              ('drumrat', (130, 0)), ('drumlonagher', (151, 0)), ('drumlaght', (67, 10)),
                              ('donegal', (1382, 5)), ('tullaghcullion', (77, 15)), ('glebe', (93, 10)),
                              ('tully', (121, 5)), ('ardeskin', (40, 0)), ('drumgowan', (211, 5)), ('tawnalary', (63, 10)),
                              ('rarooey', (56, 5)), ('raforker', (78, 10)), ('brookfield', (84, 15)), ('drumbar', (96, 15)),
                              ('ardlenagh', (47, 10)), ('lurganboy', (134, 0)), ('muckros', (144, 5)), ('ardchicken', (60, 15)),
                              ('friarsbush', (6, 10)), ('cornaveagh', (41, 0)), ('corracramph', (45, 5)), ('goladoo', (58, 13)),
                              ('ardinawark', (72, 15)), ('tawnawully-mountains', (47, 0)),
                              ('garvagh', (60, 5)), ('ardatowel', (43, 5)), ('ardnableask', (52, 15)), ('tawnaghlahan', (40, 0)),
                              ('ardeevin', (45, 6)), ('milltown-14244', (61, 15)), ('tawnaghgorm', (65, 10)), ('leghawny', (103, 10)),
                              ('drumnahoul', (76, 10)), ('drumadoney', (46, 10)), ('drummenny-upper', (100, 5)),
                              ('drummenny-middle', (88, 6)), ('drummenny-lower', (105, 0)), ('finnadoos', (63, 0)), ('aghlem', (82, 0)),
                              ('meenadreen', (80, 4)), ('loughcuill', (9, 10)), ('loughkip', (13, 10)), ('tullyloskan', (85, 10)),
                              ('ardnagassan', (64, 18)), ('druminardagh', (104, 15)), ('drumcroagh', (90, 16)), ('tawnagh', (66, 10)),
                              ('whitehill', (28, 15))):
        assert pence(townland, 'total') == printed[0] * 240 + printed[1] * 12, townland


def test_a_part_page_is_not_used(tmp_path):
    folder = tmp_path / 'data/source/griffiths/printed'
    folder.mkdir(parents=True)
    (folder / 'coverage.csv').write_text('townland,parish,pages,complete,notes\nalpha,Donegal,1,no,\n')
    assert gv.load('alpha', tmp_path) is None


def test_bracketed_lines_are_one_row_and_two_names_are_two():
    rows = gv.load('druminnin')['rows']
    assert [r['lot'] for r in rows if r['occ'] == 'Michael Cassidy'] == ['4 to 6']
    thomas = gv.load('mullanalamphry')['rows'][:2]
    assert [r['occ'] for r in thomas] == ['Michael Thomas', 'Philip Thomas']
    assert all(r['total'].endswith('shared') for r in thomas)


def test_shared_land_is_listed_with_each_holder():
    lots = {r['occ']: r['lot'] for r in gv.load('finnabanes')['rows']}
    assert lots['Margaret Rea'] == '4, 5, 6, 7, 4b'
    assert lots['Danl. McRuddin, jun.'] == '20, 21, 22, 21b'


def test_town_lines_are_labelled_by_street():
    lots = {r['occ']: r['lot'] for r in gv.load('donegal')['rows']}
    assert lots['Reps. Joseph McGinty'] == 'Main-street 87'
    assert lots['Alexander Faucett'] == 'Bridge-street 4 a,b'
    assert "John Rea's lodgers" not in [r['occ'] for r in gv.occupiers('donegal')]


def test_exempt_property_and_institutions_are_not_families():
    for townland in ('clarcam', 'spierstown', 'keadew-lower'):
        names = [r['occ'] for r in gv.occupiers(townland)]
        assert not {'School-house & office', 'R. C. Chapel & grave-yd.', 'Wesleyan Methodist Society',
                    'Police-barrack, offices, and garden'} & set(names), townland


def test_every_complete_townland_has_rows():
    with (FOLDER / 'coverage.csv').open(encoding='utf-8') as f:
        for r in csv.DictReader(f):
            assert bool(gv.load(r['townland'])) == (r['complete'] == 'yes')


def test_a_family_card_holds_only_that_family_and_their_page():
    from tools import build_story as bd, story_families as sf
    ev = sf.valuation_event('birchhill', 1, ['McGinty'], {sf.vr.key('McGinty')})
    assert ev['rows'] and all(r['occ'].endswith('McGinty') for r in ev['rows'])
    thread = {'id': 'birchhill:family:01', 'key': 'family-01', 'valuation': ev}
    place = {'townland': 'birchhill', 'name': 'Birchhill'}
    pages = ['sources/griffiths/griffiths-donegal-p094-birchhill.jpg', 'sources/griffiths/griffiths-donegal-p096-clogher.jpg']
    beat, = bd.family_valuation_beat(thread, place, pages)
    assert beat['media'] == pages[:1]
    assert [r['ref'] for r in beat['transcript']['rows']] == [r['lot'] for r in ev['rows']]
    assert sf.valuation_event('birchhill', 1, ['Nobody'], {'nobody'}) is None
