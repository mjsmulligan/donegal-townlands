"""Tests for tools/events.py. Run from the repo root:

    python -m unittest tests.test_events -v

The register tests use a temporary CSV. The real repository is not written to."""

import csv
import datetime
import tempfile
import unittest
from pathlib import Path

from tools import events as bt

TODAY = datetime.date(2026, 11, 17)
COLS = ['row_id', 'record_type', 'page', 'record_no', 'image_url', 'reading_1_source', 'reading_1',
        'reading_2_source', 'reading_2', 'status', 'resolved_reading', 'resolution_basis',
        'resolution_by', 'resolution_date', 'resolution_note', 'comment']


def row(row_id, reading, status='agreed', comment='', rtype='baptism'):
    r = {c: '' for c in COLS}
    r.update(row_id=row_id, record_type=rtype, page='10', record_no='1', image_url='https://example.org/p10',
             reading_1=reading, status=status, comment=comment,
             resolved_reading=reading if status in ('agreed', 'resolved') else '')
    return r


NCOLS = ['row_id', 'page', 'record_no', 'date_iso', 'child_forename', 'father_forename', 'father_surname',
         'mother_forename', 'mother_surname', 'townland', 'townland_status', 'sponsor1', 'sponsor2', 'sponsor3',
         'sponsor4', 'priest', 'raw_status', 'confidence', 'open_points', 'rules_applied']


def norm(r, townland=None, status='verified', **over):
    """The normalised row for a raw test row, read from the raw string the way the real rules would."""
    parts = [x.strip() for x in r['resolved_reading'].split(' | ')] if r['resolved_reading'] else []
    n = {c: '' for c in NCOLS}
    n.update(row_id=r['row_id'], page='10', record_no='1', raw_status=r['status'])
    if len(parts) >= 6:
        day = bt.parse_date(parts[0])
        words = lambda t: t[2:].strip().rsplit(' ', 1) if t[2:].strip() else ['', '']
        f, m = words(parts[2]), words(parts[3])
        n.update(date_iso=day.isoformat() if day else '1875-06', child_forename=parts[1],
                 father_forename=f[0] if len(f) > 1 else '', father_surname=f[-1],
                 mother_forename=m[0] if len(m) > 1 else '', mother_surname=m[-1])
        for i, sp in enumerate([x.strip() for x in parts[5][2:].split(';') if x.strip()][:4], 1):
            n['sponsor%d' % i] = sp
        place = parts[4].rstrip('?[] ')
        n.update(townland=place if townland is None else townland, townland_status=status if (place or townland) else '')
    n.update(over)
    return n


def events_from(rows, norm_rows=None):
    with tempfile.TemporaryDirectory() as tmp:
        path, npath = Path(tmp) / 'b.csv', Path(tmp) / 'n.csv'
        with path.open('w', encoding='utf-8', newline='') as h:
            w = csv.DictWriter(h, fieldnames=COLS)
            w.writeheader()
            w.writerows(rows)
        with npath.open('w', encoding='utf-8', newline='') as h:
            w = csv.DictWriter(h, fieldnames=NCOLS)
            w.writeheader()
            w.writerows(norm_rows if norm_rows is not None else [norm(r) for r in rows if r['record_type'] == 'baptism'])
        return bt.baptism_events('Cullionboy', TODAY, register=path, normalised=npath)


GOOD = '11 Jun 1875 | Joseph | F: Thomas Kelly | M: Margaret Carr | Cullionboy | S: James Hone; Bridgt. Harvey | J. W.'


class DateTests(unittest.TestCase):
    def test_exact_date(self):
        self.assertEqual(bt.parse_date('11 Jun 1875'), datetime.date(1875, 6, 11))

    def test_incomplete_dates_are_not_placed(self):
        for text in ('Jun 1875', '1875', 'Decr. 18th', ''):
            self.assertIsNone(bt.parse_date(text), text)


class BaptismTests(unittest.TestCase):
    def test_explicit_townland_is_collected_with_recorded_names(self):
        events, skipped = events_from([row('A', GOOD)])
        self.assertEqual(len(events), 1)
        e = events[0]
        self.assertEqual(e['date']['label'], '11 June 1875')
        self.assertEqual(e['association']['basis'], 'page_place')
        self.assertEqual([p['name'] for p in e['people']][:3], ['Joseph', 'Thomas Kelly', 'Margaret Carr'])
        self.assertEqual(skipped, [])

    def test_a_disputed_reading_is_published_with_what_is_open_and_both_readings(self):
        r = row('D', GOOD, status='disputed')
        r['reading_2'] = GOOD.replace('11 Jun', '15 Jun')
        points = '[{"what": "day", "a": "11", "b": "15"}]'
        events, skipped = events_from([r], [norm(row('D', GOOD), raw_status='disputed', open_points=points)])
        self.assertEqual(skipped, [])
        self.assertEqual(events[0]['uncertain'], [{'what': 'day', 'a': '11', 'b': '15'}])
        self.assertEqual(events[0]['readings'], [GOOD, r['reading_2']])
        self.assertEqual(events[0]['association']['basis'], 'page_place')

    def test_a_disputed_place_is_told_as_doubtful(self):
        r = row('D', GOOD, status='disputed')
        points = '[{"what": "place", "a": "Cullionboy", "b": "Clogher"}]'
        events, _ = events_from([r], [norm(row('D', GOOD), raw_status='disputed', open_points=points)])
        self.assertEqual(events[0]['association']['basis'], 'page_place_doubtful')

    def test_a_reading_with_one_reader_is_published(self):
        events, skipped = events_from([row('S', GOOD, status='single_reader')],
                                      [norm(row('S', GOOD), raw_status='single_reader')])
        self.assertEqual((len(events), skipped), (1, []))

    def test_an_unresolved_reading_is_not_published(self):
        events, skipped = events_from([row('U', GOOD, status='unresolved')],
                                      [norm(row('U', GOOD), raw_status='unresolved')])
        self.assertEqual(events, [])
        self.assertEqual(skipped[0][0], 'U')

    def test_other_townland_is_not_collected(self):
        other = GOOD.replace('Cullionboy', 'Clogher')
        events, skipped = events_from([row('C', other)])
        self.assertEqual((events, skipped), ([], []))

    def test_blank_place_is_never_attributed(self):
        blank = GOOD.replace('Cullionboy', '')
        events, _ = events_from([row('B', blank)])
        self.assertEqual(events, [])

    def test_blotted_place_is_kept_and_marked_doubtful(self):
        events, _ = events_from([row('K', GOOD, comment='Page notes: Place blotted, reads Cullionboy or similar')])
        self.assertEqual(events[0]['association']['basis'], 'page_place_doubtful')

    def test_blotted_place_confirmed_by_a_person_is_no_longer_doubtful(self):
        r = row('K', GOOD, status='resolved', comment='Page notes: Place blotted, reads Cullionboy or similar')
        r.update(resolution_by='user', resolution_note='Place confirmed as Cullionboy by the user from the page image')
        events, _ = events_from([r])
        self.assertEqual(events[0]['association']['basis'], 'page_place')

    def test_resolved_for_another_reason_stays_doubtful(self):
        r = row('K', GOOD, status='resolved', comment='Page notes: Place blotted, reads Cullionboy or similar')
        r.update(resolution_by='user', resolution_note='Date settled from the image')
        events, _ = events_from([r])
        self.assertEqual(events[0]['association']['basis'], 'page_place_doubtful')

    def test_marriages_are_never_collected(self):
        events, _ = events_from([row('M', GOOD, rtype='marriage')])
        self.assertEqual(events, [])

    def test_baptism_under_100_years_is_withheld(self):
        recent = GOOD.replace('1875', '1930')
        events, skipped = events_from([row('R', recent)])
        self.assertEqual(events, [])
        self.assertIn('100 years', skipped[0][1])

    def test_title_carries_the_fathers_surname(self):
        events, _ = events_from([row('A', GOOD)])
        self.assertEqual(events[0]['title'], 'Baptism of Joseph Kelly')

    def test_title_without_a_father_names_the_mother_and_gives_no_surname(self):
        events, _ = events_from([row('N', GOOD.replace('F: Thomas Kelly', 'F:'))])
        self.assertEqual(events[0]['title'], 'Baptism of Joseph, child of Margaret Carr')

    def test_every_event_has_a_media_list(self):
        events, _ = events_from([row('A', GOOD)])
        self.assertEqual(events[0]['media'], [])

    def test_a_month_only_date_is_told_by_the_month(self):
        events, skipped = events_from([row('X', GOOD.replace('11 Jun 1875', 'Jun 1875'))])
        self.assertEqual(skipped, [])
        self.assertEqual(events[0]['date'], {'kind': 'month', 'label': 'June 1875', 'iso': '1875-06'})

    def test_no_date_at_all_is_not_placed(self):
        r = row('X', GOOD)
        events, skipped = events_from([r], [norm(r, date_iso='')])
        self.assertEqual(events, [])
        self.assertIn('no date', skipped[0][1])

class NormalisedBaptismTests(unittest.TestCase):
    """DECISIONS.md, 2026-11-21: baptisms are attached by the normalised place and shown with the
    normalised spellings."""
    WRITTEN = '11 Jun 1875 | Margt. | F: Thomas Kelly | M: Margaret Carr | Cullyboy | S: James Hone | J. W.'

    def run_case(self, status, townland='Cullionboy'):
        r = row('V', self.WRITTEN)
        return events_from([r], [norm(r, townland=townland, status=status, child_forename='Margaret')])

    def test_a_variant_spelling_resolves_to_the_townland_and_says_so(self):
        events, _ = self.run_case('dictionary')
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]['association']['basis'], 'page_place')
        self.assertIn('writes the place as Cullyboy, read as Cullionboy', events[0]['association']['label'])
        self.assertEqual(events[0]['recorded'], self.WRITTEN)

    def test_normalised_names_are_shown_not_the_abbreviation(self):
        events, _ = self.run_case('verified')
        self.assertEqual(events[0]['title'], 'Baptism of Margaret Kelly')
        self.assertEqual(events[0]['people'][0]['name'], 'Margaret')

    def test_a_probable_place_is_kept_and_doubtful(self):
        events, _ = self.run_case('probable')
        self.assertEqual(events[0]['association']['basis'], 'page_place_doubtful')

    def test_unresolved_ambiguous_and_unmapped_places_are_never_attributed(self):
        for status in ('ambiguous', 'unresolved', 'unmapped', 'institution', ''):
            events, skipped = self.run_case(status)
            self.assertEqual((events, skipped), ([], []), status)

    def test_a_place_resolved_to_another_townland_is_not_collected(self):
        self.assertEqual(self.run_case('verified', townland='Clogher'), ([], []))


class RealCaseTests(unittest.TestCase):
    """events_for over made-up cases in a temporary folder (the Clogher tests below still read the real files)."""

    def feed(self, slug, census=(), valuation=False):
        import json
        from unittest import mock
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            base = root / 'townlands' / slug
            (base / 'records').mkdir(parents=True)
            (base / 'place.json').write_text(json.dumps({'name_en': slug.title()}), encoding='utf-8')
            if census:
                people = [{'h': 1, 's': 'Zzalpha', 'f': 'Pat', 'a': 40, 'r': 'Head'}]
                (base / 'records' / 'census.json').write_text(json.dumps({y: people for y in census}), encoding='utf-8')
            if valuation:
                (base / 'records' / 'griffiths_index.json').write_text(
                    json.dumps({'rows': [{'role': 'occupier', 'listing_url': ''}], 'griffiths_place_id': '1'}), encoding='utf-8')
            bap = {'id': f'{slug}:baptism:1', 'type': 'baptism', 'date': {'kind': 'exact', 'label': '1 May 1860', 'iso': '1860-05-01'},
                   'sort': '1860-05-01', 'title': 'Baptism of Pat', 'text': '', 'people': [], 'media': [],
                   'association': {'basis': 'page_place', 'label': 'Written as ' + slug.title() + '.'},
                   'source': {'label': 'Register', 'url': '', 'reference': '1'}, 'register': 'tawnawilly'}
            with mock.patch.object(bt, 'ROOT', root), \
                    mock.patch.object(bt, 'baptism_events', return_value=([bap], [])), \
                    mock.patch.object(bt, 'marriage_events', return_value=([], [])):
                return bt.events_for(slug, TODAY)

    def test_a_feed_is_ordered_and_needs_no_links(self):
        feed = self.feed('alpha', census=('1901', '1911'), valuation=True)
        keys = [(e['sort']) for e in feed['events']]
        self.assertEqual(keys, sorted(keys))
        types = {e['type'] for e in feed['events']}
        self.assertTrue({'valuation', 'census'} <= types)
        for e in feed['events']:
            self.assertTrue(e['id'] and e['source']['label'] and e['association']['basis'])
            self.assertNotIn('person_id', e)
            self.assertNotIn('family', e)

    def test_every_event_has_a_media_field_and_nothing_undated(self):
        feed = self.feed('alpha', census=('1901',), valuation=True)
        for e in feed['events']:
            self.assertIn('media', e)
            self.assertTrue(e['date']['label'])

    def test_clogher_valuation_comes_from_the_authored_transcription(self):
        feed = bt.events_for('clogher', TODAY)
        val = [e for e in feed['events'] if e['type'] == 'valuation'][0]
        self.assertIn('Parish of Donegal', val['source']['label'])
        self.assertEqual(val['date']['label'], 'The 1850s')

    def test_clogher_baptisms_are_only_those_whose_place_is_clogher(self):
        feed = bt.events_for('clogher', TODAY)
        bap = [e for e in feed['events'] if e['type'] == 'baptism']
        self.assertTrue(bap)
        for e in bap:
            self.assertIn('Clogher.', e['association']['label'])
            self.assertTrue(e['title'].startswith('Baptism of '))

    def test_a_place_only_case_has_no_valuation(self):
        feed = self.feed('beta', census=('1901', '1911', '1926'))
        types = [e['type'] for e in feed['events']]
        self.assertEqual(feed['town']['name'], 'Beta')
        self.assertNotIn('valuation', types)
        self.assertEqual(types.count('census'), 3)
        self.assertEqual(types.count('baptism'), 1)

    def test_valuation_is_approximate(self):
        feed = self.feed('alpha', valuation=True)
        val = [e for e in feed['events'] if e['type'] == 'valuation'][0]
        self.assertEqual(val['date']['label'], 'The 1850s')
        self.assertTrue(val['approximate_sort'])


if __name__ == '__main__':
    unittest.main()


class DrumhomeRegisterTests(unittest.TestCase):
    """The Drumhome register is read from its own files, with a single reader accepted and doubt named."""

    COLS = ['row_id', 'page', 'record_no', 'date_iso', 'child_forename', 'father_forename', 'father_surname',
            'mother_forename', 'mother_surname', 'residence_as_written', 'townland', 'townland_status',
            'logainm_id', 'sponsor1', 'sponsor2', 'raw_status', 'doubtful_fields']

    def run_case(self, **over):
        row = {c: '' for c in self.COLS}
        row.update(row_id='DRH-B-p004-r9', page='4', record_no='9', date_iso='1866-07-07', child_forename='Eleanora',
                   father_forename='Jacobus', father_surname='Dougherty', mother_forename='Catharina',
                   mother_surname='Cunningham', residence_as_written='Rossilly', townland='Rossilly',
                   townland_status='alias', logainm_id='1', raw_status='single_reader')
        row.update(over)
        with tempfile.TemporaryDirectory() as d:
            nor = Path(d) / 'n.csv'
            with nor.open('w', newline='', encoding='utf-8') as h:
                w = csv.DictWriter(h, self.COLS)
                w.writeheader()
                w.writerow(row)
            cfg = dict(bt.REGISTERS['drumhome'], normalised=nor, raw=Path(d) / 'missing.csv')
            return bt.register_baptisms('drumhome', cfg, 'Rossilly', TODAY, '1')

    def test_a_single_reader_row_is_published(self):
        events, skipped = self.run_case()
        self.assertEqual((len(events), skipped), (1, []))
        self.assertEqual(events[0]['register'], 'drumhome')
        self.assertNotIn('unclear', events[0])
        self.assertEqual(events[0]['association']['basis'], 'page_place')

    def test_every_register_publishes_a_single_reader(self):
        for cfg in bt.REGISTERS.values():
            self.assertIn('single_reader', cfg['readings'])

    def test_a_doubtful_date_and_mother_are_named(self):
        events, _ = self.run_case(doubtful_fields='date;mother;sponsor1')
        self.assertEqual(events[0]['unclear'], ['date', "mother's name"])      # a sponsor is not in the caption

    def test_a_doubtful_residence_is_told_with_possibly(self):
        events, _ = self.run_case(doubtful_fields='residence')
        self.assertEqual(events[0]['association']['basis'], 'page_place_doubtful')

    def test_an_unmatched_residence_attaches_nothing(self):
        events, _ = self.run_case(townland='', townland_status='unmatched', logainm_id='')
        self.assertEqual(events, [])

    def test_a_row_under_100_years_old_is_withheld(self):
        events, skipped = self.run_case(date_iso='1930-01-01')
        self.assertEqual((events, skipped[0][1]), ([], 'under 100 years old, not published'))


class DrumhomeMarriageTests(unittest.TestCase):
    """A Drumhome marriage belongs to a townland by the couple's or their parents' residence, never a witness's."""

    COLS = ['row_id', 'page', 'record_no', 'date_iso', 'groom_forename', 'groom_surname', 'bride_forename',
            'bride_surname', 'groom_residence_as_written', 'groom_townland', 'groom_logainm_id',
            'bride_residence_as_written', 'bride_townland', 'bride_logainm_id',
            'groom_parents_residence_as_written', 'groom_parents_townland', 'groom_parents_logainm_id',
            'bride_parents_residence_as_written', 'bride_parents_townland', 'bride_parents_logainm_id',
            'witness1', 'witness2', 'witness3', 'raw_status', 'doubtful_fields']

    def run_case(self, **over):
        row = {c: '' for c in self.COLS}
        row.update(row_id='DRH-M-p006-r1', page='6', record_no='1', date_iso='1870-07-17', groom_forename='Daniel',
                   groom_surname='Quinn', bride_forename='Margarita', bride_surname='Flanagan',
                   witness1='Sara Trower', raw_status='single_reader')
        row.update(over)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'm.csv'
            with path.open('w', newline='', encoding='utf-8') as h:
                w = csv.DictWriter(h, self.COLS)
                w.writeheader()
                w.writerow(row)
            cfg = dict(bt.REGISTERS['drumhome'], marriages=path, marriages_raw=Path(d) / 'missing.csv')
            old = bt.REGISTERS
            bt.REGISTERS = {'drumhome': cfg}
            try:
                return bt.marriage_events('Ballynakillew', TODAY, '5')
            finally:
                bt.REGISTERS = old

    def test_the_grooms_residence_places_it(self):
        events, _ = self.run_case(groom_residence_as_written='Ballynakillew', groom_townland='Ballynakillew', groom_logainm_id='5')
        self.assertEqual((len(events), events[0]['via'], events[0]['whose']), (1, ['groom'], 'groom'))
        self.assertEqual(events[0]['association']['basis'], 'page_place')

    def test_the_brides_parents_place_it_and_the_bride_is_the_family(self):
        events, _ = self.run_case(bride_parents_residence_as_written='Ballynakillew', bride_parents_townland='Ballynakillew',
                                  bride_parents_logainm_id='5')
        self.assertEqual((events[0]['via'], events[0]['whose']), (['bride_parents'], 'bride'))

    def test_a_witness_residence_never_places_it(self):
        events, _ = self.run_case(witness1='Sara Trower')
        self.assertEqual(events, [])

    def test_another_townland_attaches_nothing(self):
        events, _ = self.run_case(groom_residence_as_written='Golard', groom_townland='Golard', groom_logainm_id='9')
        self.assertEqual(events, [])

    def test_a_doubtful_residence_is_told_with_possibly(self):
        events, _ = self.run_case(groom_residence_as_written='Ballynakillew', groom_townland='Ballynakillew',
                                  groom_logainm_id='5', doubtful_fields='groom_residence')
        self.assertEqual(events[0]['association']['basis'], 'page_place_doubtful')

    def test_one_firm_residence_keeps_it_stated(self):
        events, _ = self.run_case(groom_residence_as_written='Ballynakillew', groom_townland='Ballynakillew', groom_logainm_id='5',
                                  bride_residence_as_written='Ballynakillew', bride_townland='Ballynakillew', bride_logainm_id='5',
                                  doubtful_fields='groom_residence')
        self.assertEqual(events[0]['association']['basis'], 'page_place')

    def test_a_marriage_under_75_years_old_is_withheld(self):
        events, skipped = self.run_case(date_iso='1960-01-01', groom_residence_as_written='Ballynakillew',
                                        groom_townland='Ballynakillew', groom_logainm_id='5')
        self.assertEqual((events, skipped[0][1]), ([], 'under 75 years old, not published'))

    def test_the_names_the_reader_doubted_are_named(self):
        events, _ = self.run_case(groom_residence_as_written='Ballynakillew', groom_townland='Ballynakillew', groom_logainm_id='5',
                                  doubtful_fields='bride;date')
        self.assertEqual(events[0]['unclear'], ['date', "bride's name"])
