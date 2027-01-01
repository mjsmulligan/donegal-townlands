"""Tests for tools/build_story.py (docs/TOWNLAND_STORY_SPEC.md).
Run from the repo root:

    python -m pytest -q tests/test_build_story.py

The generator is tested through `generate`, which takes already collected events, so no real
repository file is read or written."""

import datetime
import json
import pathlib
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools import build_story as bd

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None

TODAY = datetime.date(2026, 11, 20)
PLACE = {'logainm_id': 13967, 'latitude': 54.68, 'longitude': -7.97, 'name_ga': 'Cuilleann Buí'}


def census(year, people, houses):
    return {'id': f'cullionboy:census:{year}', 'type': 'census', 'milestone': True,
            'date': {'kind': 'year', 'label': str(year), 'iso': str(year)}, 'sort': f'{year}-01-01',
            'approximate_sort': True, 'title': f'The {year} census',
            'text': f'{people} people in {houses} households were recorded in the townland.',
            'people': [], 'media': [], 'association': {'basis': 'return_for_townland', 'label': ''},
            'source': {'label': 'NAI', 'url': '', 'reference': str(year)}}


def valuation(count=25):
    return {'id': 'cullionboy:valuation:griffiths', 'type': 'valuation', 'milestone': True,
            'date': {'kind': 'range', 'label': 'The 1850s', 'iso': '1850/1859'}, 'sort': '1855-07-01',
            'approximate_sort': True, 'title': "Griffith's Valuation",
            'text': f'The land and its occupiers were valued and listed. {count} occupiers are named for the townland.',
            'people': [], 'media': [], 'association': {'basis': 'townland_entry', 'label': ''},
            'source': {'label': "Griffith's", 'url': '', 'reference': ''}}


def estate(year, holdings, tenants):
    return {'id': f'cullionboy:estate:{year}', 'type': 'estate', 'milestone': True,
            'date': {'kind': 'year', 'label': str(year), 'iso': str(year)}, 'sort': f'{year}-01-01',
            'approximate_sort': True, 'title': f'The estate record of {year}',
            'text': f'{tenants} tenants are named in {holdings} holdings.',
            'estate': {'holdings': holdings, 'tenants': tenants},
            'people': [], 'media': [], 'association': {'basis': 'townland_entry', 'label': ''},
            'source': {'label': 'Estate', 'url': '', 'reference': ''}}


def family(n, text='Patrick Gildea held land in 1825 and in 1831.'):
    return {'id': f'cullionboy:family:{n:02d}', 'type': 'family', 'milestone': True,
            'date': {'kind': 'range', 'label': 'From 1825', 'iso': ''}, 'sort': f'1855-07-0{n + 1}',
            'approximate_sort': True, 'title': 'The Gildea family', 'text': text,
            'people': [], 'media': [], 'association': {'basis': 'authored_family_beat', 'label': ''},
            'source': {'label': 'Crosswalk', 'url': '', 'reference': ''}}


def told(*labels):
    """The family threads of a case, each holding one authored family beat (family 01, 02 and so on)."""
    threads = []
    for n, label in enumerate(labels, 1):
        fid = f'cullionboy:family:{n:02d}'
        pres = {'id': f'cullionboy:familypresence:{n:02d}', 'type': 'family_presence', 'milestone': False,
                'date': {'kind': 'range', 'label': '1825 to 1911', 'iso': '1825'}, 'sort': '1825-01-01',
                'approximate_sort': True, 'title': f'The {label} family', 'text': 'In the records from 1825 to 1911.',
                'people': [], 'media': [], 'first': 1825, 'last': 1911,
                'association': {'basis': 'authored_family_beat', 'label': ''}}
        threads.append({'id': fid, 'label': label, 'labels': [label], 'presence': pres, 'start_sort': '1825-01-01',
                        'span': 86, 'sources': 2, 'households': 0, 'events': []})
    return {'names': {'families': len(labels)}, 'threads': threads, 'highlights': [], 'register': None}


def baptism(row, iso, child, father='', mother='', doubt=False):
    y, m, d = iso.split('-')
    months = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September',
              'October', 'November', 'December']
    people = [{'name': child, 'role': 'child baptised'}]
    if father:
        people.append({'name': father, 'role': 'father'})
    if mother:
        people.append({'name': mother, 'role': 'mother'})
    return {'id': f'cullionboy:baptism:{row}', 'type': 'baptism',
            'date': {'kind': 'exact', 'label': f'{int(d)} {months[int(m) - 1]} {y}', 'iso': iso},
            'sort': iso, 'title': 'Baptism of ' + child, 'text': '', 'people': people, 'media': [],
            'association': {'basis': 'page_place_doubtful' if doubt else 'page_place', 'label': ''},
            'source': {'label': 'Register', 'url': '', 'reference': row}}


def build(events, **kw):
    return bd.generate('Cullionboy', 'cullionboy', PLACE, events, today=TODAY, **kw)


def beats_of(doc):
    return [b for c in doc['chapters'] for b in c['beats']]


FULL = [valuation(), census(1901, 93, 18), census(1911, 72, 16), census(1926, 79, 15)]


class GenerationTests(unittest.TestCase):
    def test_required_fields_and_unique_ids(self):
        doc, _ = build(FULL)
        ids = [b['id'] for b in beats_of(doc)]
        self.assertEqual(len(ids), len(set(ids)))
        for b in beats_of(doc):
            for f in bd.REQUIRED:
                self.assertTrue(b[f] not in (None, '', {}), (b['id'], f))

    def test_deterministic(self):
        a, _ = build(FULL)
        b, _ = build(list(reversed(FULL)))
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))

    def test_beats_in_time_order_and_no_empty_chapter(self):
        doc, _ = build(FULL + [baptism('A', '1875-06-11', 'Joseph Kelly', 'Thomas Kelly', 'Margaret Carr')])
        sorts = [b['time']['sort'] for b in beats_of(doc)]
        self.assertEqual(sorts, sorted(sorts))
        for c in doc['chapters']:
            self.assertTrue(c['beats'])

    def test_every_evidence_event_exists(self):
        doc, _ = build(FULL)
        known = {e['id'] for e in FULL}
        for b in beats_of(doc):
            for eid in b['evidence']['events']:
                self.assertIn(eid, known)
        bad = dict(beats_of(doc)[2])
        bad['evidence'] = dict(bad['evidence'], events=['cullionboy:census:1999'])
        self.assertTrue(any('not found' in p for p in bd.check_beat(bad, {e['id']: e for e in FULL}, known)))

    def test_missing_caption_is_named(self):
        doc, _ = build(FULL)
        b = dict(beats_of(doc)[1], caption='')
        self.assertIn('missing caption', bd.check_beat(b, {e['id']: e for e in FULL}, {e['id'] for e in FULL}))

    def test_the_same_pages_produce_one_file_only(self):
        doc, refused = build(FULL)
        self.assertEqual(refused, [])
        self.assertEqual(doc['schema'], 1)
        self.assertEqual(doc['generated_by'], 'donegal-townlands.build_story')


class CaptionTests(unittest.TestCase):
    def check(self, caption, certainty='stated', kind='census'):
        doc, _ = build(FULL)
        b = dict(next(x for x in beats_of(doc) if x['kind'] == kind), caption=caption)
        b['evidence'] = dict(b['evidence'], certainty=certainty)
        by = {e['id']: e for e in FULL}
        return bd.check_beat(b, by, set(by))

    def test_dash_characters_fail(self):
        self.assertTrue(any('dash' in p for p in self.check('In 1901 there were 93 people ' + chr(0x2014) + ' many.')))

    def test_source_talk_and_hedges_fail(self):
        self.assertTrue(any('source talk' in p for p in self.check('The records show 93 people in 1901.')))
        self.assertTrue(any('hedge' in p for p in self.check('In 1901 there were probably 93 people.')))

    def test_possibly_only_where_possible(self):
        self.assertTrue(any('not possible' in p for p in self.check('In 1901 there were possibly 93 people.')))
        self.assertTrue(any('must say' in p for p in self.check('In 1901 there were 93 people.', 'possible')))
        self.assertEqual(self.check('In 1901 there were possibly 93 people.', 'possible'), [])
        self.assertTrue(any('must say' in p for p in
                            self.check('Possibly possibly 93 people in 1901.', 'possible')))

    def test_number_not_in_evidence_fails(self):
        self.assertTrue(any('not in the evidence' in p for p in self.check('In 1901 there were 94 people.')))
        self.assertTrue(any('not in the evidence' in p for p in self.check('In 1901 there were ninety-four people.')))
        self.assertEqual(self.check('In 1901 there were 93 people.'), [])

    def test_numbers_up_to_twenty_are_words(self):
        self.assertEqual(bd.num(16), 'sixteen')
        self.assertEqual(bd.num(93), '93')


class EstateBeatTests(unittest.TestCase):
    """Estate records before Griffith's (the user, 2026-11-24): one beat per dated estate source."""

    def test_estate_beats_come_first_and_say_the_numbers(self):
        doc, _ = build([estate(1825, 17, 22), estate(1831, 22, 22)] + FULL)
        beats = beats_of(doc)
        kinds = [b['kind'] for b in beats]
        self.assertEqual(kinds[:4], ['title', 'estate', 'estate', 'valuation'])
        caps = [b['caption'] for b in beats if b['kind'] == 'estate']
        self.assertIn('seventeen holdings', caps[0])
        self.assertIn('22 tenants', caps[0])
        self.assertIn('1831', caps[1])
        self.assertEqual(beats[0]['caption'].split('. ')[1][:23], 'Its story here runs fro')
        self.assertIn('from 1825', beats[0]['caption'])

    def test_estate_counts_are_carried(self):
        doc, _ = build([estate(1825, 17, 22)] + FULL)
        b = [b for b in beats_of(doc) if b['kind'] == 'estate'][0]
        self.assertEqual(b['counts'], {'holdings': 17, 'tenants': 22})


class NoChangeBeatTests(unittest.TestCase):
    """The user chose on 2026-11-22 to drop the second telling of each census year."""

    def test_each_census_year_is_told_once(self):
        doc, _ = build(FULL)
        kinds = [b['kind'] for b in beats_of(doc)]
        self.assertEqual(kinds.count('census'), 3)
        self.assertNotIn('change', kinds)
        self.assertFalse(hasattr(bd, 'change_beat'))

    def test_people_are_written_like_households(self):
        doc, _ = build([census(1911, 6, 2), census(1926, 3, 2)])
        caps = [b['caption'] for b in beats_of(doc) if b['kind'] == 'census']
        self.assertTrue(any('six people in two households' in c for c in caps), caps)
        self.assertTrue(any('three people in two households' in c for c in caps), caps)
        doc, _ = build(FULL)
        self.assertTrue(any('93 people in eighteen households' in b['caption'] for b in beats_of(doc)))


class PrivacyTests(unittest.TestCase):
    def test_recent_baptism_is_refused_and_listed(self):
        recent = baptism('R', '1930-01-02', 'Recent Child')
        doc, refused = build(FULL + [recent])
        self.assertEqual([r[0] for r in refused], [recent['id']])
        self.assertFalse([b for b in beats_of(doc) if b['kind'] == 'baptism'])

    def test_census_is_not_withheld(self):  # CLAUDE.md, 2026-11-02
        doc, refused = build(FULL)
        self.assertEqual(refused, [])
        self.assertEqual(len([b for b in beats_of(doc) if b['kind'] == 'census']), 3)


class BaptismTests(unittest.TestCase):
    def test_doubtful_place_says_possibly_once_and_is_possible(self):
        doc, _ = build(FULL + [baptism('B', '1875-06-11', 'Joseph Kelly', 'Thomas Kelly', 'Margaret Carr', doubt=True)])
        b = next(x for x in beats_of(doc) if x['kind'] == 'baptism')
        self.assertEqual(b['evidence']['certainty'], 'possible')
        self.assertEqual(b['caption'].lower().count('possibly'), 1)

    def test_certain_place_is_stated_and_not_hedged(self):
        doc, _ = build(FULL + [baptism('B', '1875-06-11', 'Joseph Kelly', 'Thomas Kelly', 'Margaret Carr')])
        b = next(x for x in beats_of(doc) if x['kind'] == 'baptism')
        self.assertEqual(b['evidence']['certainty'], 'stated')
        self.assertNotIn('possibly', b['caption'].lower())

    def test_several_in_one_year_make_one_beat(self):
        evs = [baptism('A', '1875-03-31', 'Edward Harraghy'), baptism('B', '1875-06-11', 'Joseph Kelly'),
               baptism('C', '1875-07-10', 'Margaret McGinty')]
        doc, _ = build(FULL + evs)
        bs = [x for x in beats_of(doc) if x['kind'] == 'baptism']
        self.assertEqual(len(bs), 1)
        self.assertEqual(len(bs[0]['evidence']['events']), 3)
        self.assertTrue(bs[0]['caption'].startswith('Three children'))


class DisputedBaptismTests(unittest.TestCase):
    """DECISIONS.md, 2026-12-12: a baptism the readers disagree on, or dated by month only, is told, naming what is open."""

    def disputed(self, points, iso='1875-08-13', **kw):
        e = baptism('D', iso, 'Patrick Cassidy', 'Francis Cassidy', 'Sarah Friel', **kw)
        e['uncertain'] = points
        e['readings'] = ['13 Aug 1875 | Patrick', 'Aug. 15th | Patrick']
        return e

    def beat(self, *events):
        doc, _ = build(FULL + list(events))
        return next(x for x in beats_of(doc) if x['kind'] == 'baptism')

    def test_the_open_detail_is_named_in_plain_words(self):
        b = self.beat(self.disputed([{'what': 'day', 'a': '13', 'b': '15'}]))
        self.assertEqual(b['caption'], 'Patrick Cassidy was baptised on 13 August 1875. Francis Cassidy and Sarah Friel '
                                       'were the parents. The day reads as 13 or 15.')
        self.assertEqual(b['evidence']['certainty'], 'stated')

    def test_a_reading_that_ends_in_a_full_stop_does_not_double_it(self):
        b = self.beat(self.disputed([{'what': "sponsor's first name", 'a': 'Louis', 'b': 'Laur.'}]))
        self.assertTrue(b['caption'].endswith('reads as Louis or Laur.'))

    def test_a_disputed_place_is_possible_and_says_possibly_once(self):
        b = self.beat(self.disputed([{'what': 'place', 'a': 'Ardnagassan', 'b': 'Ardagubo'}], doubt=True))
        self.assertEqual(b['evidence']['certainty'], 'possible')
        self.assertIn('The place reads as Ardnagassan or Ardagubo.', b['caption'])
        self.assertEqual(b['caption'].lower().count('possibly'), 1)

    def test_no_more_than_three_details_are_named(self):
        pts = [{'what': w, 'a': 'x', 'b': 'y'} for w in ('day', 'month', 'place', "father's surname")]
        self.assertTrue(self.beat(self.disputed(pts, doubt=True))['caption'].endswith(
            'Other details are also read differently. The family was possibly from Cullionboy.'))

    def test_a_month_only_baptism_is_told_by_the_month(self):
        e = baptism('M', '1875-08-01', 'Patrick Cassidy', 'Francis Cassidy', 'Sarah Friel')
        e['date'] = {'kind': 'month', 'label': 'August 1875', 'iso': '1875-08'}
        self.assertTrue(self.beat(e)['caption'].startswith('Patrick Cassidy was baptised in August 1875.'))

    def test_several_in_a_year_name_each_open_detail_for_its_child(self):
        a = self.disputed([{'what': 'day', 'a': '13', 'b': '15'}])
        b = baptism('E', '1875-03-31', 'Edward Harraghy')
        m = baptism('F', '1875-09-01', 'Mary Kelly')
        m['date'] = {'kind': 'month', 'label': 'September 1875', 'iso': '1875-09'}
        cap = self.beat(a, b, m)['caption']
        self.assertIn('Patrick Cassidy on 13 August', cap)
        self.assertIn('Mary Kelly in September', cap)
        self.assertIn('For Patrick, the day reads as 13 or 15.', cap)

    def test_the_records_behind_the_beat_hold_both_readings(self):
        e = self.disputed([{'what': 'day', 'a': '13', 'b': '15'}])
        e['source'] = {'label': 'Register', 'url': 'https://example.org/p', 'reference': 'D'}
        doc, _ = build(FULL + [e])
        b = next(x for x in beats_of(doc) if x['kind'] == 'baptism')
        rows = bd.page_sources(doc, FULL + [e])[b['evidence']['events'][0]]
        self.assertEqual([r['label'] for r in rows],
                         ['Register', 'First reading: 13 Aug 1875 | Patrick', 'Second reading: Aug. 15th | Patrick'])


class ThinCaseTests(unittest.TestCase):
    def test_no_events_builds_a_title_and_a_note(self):
        doc, _ = build([])
        self.assertEqual([b['kind'] for b in beats_of(doc)], ['title'])
        self.assertIn('no story', doc['note'])

    def test_one_event_builds_a_title_and_a_note(self):
        doc, _ = build([census(1901, 93, 18)])
        self.assertEqual([b['kind'] for b in beats_of(doc)], ['title'])
        self.assertIn('no story', doc['note'])


class MediaTests(unittest.TestCase):
    def test_without_media_there_are_no_photo_beats(self):
        doc, _ = build(FULL)
        self.assertFalse([b for b in beats_of(doc) if b['kind'] == 'photo'])

    def test_photo_on_an_event_adds_a_beat_and_time(self):
        row = {'file': 'kelly.jpg', 'caption': 'Bella, Rose & Mary Kate Kelly', 'alt': '', 'source': 'Personal photo'}
        plain, _ = build(FULL)
        withp, _ = build(FULL, by_event={'cullionboy:census:1911': [row]})
        photos = [b for b in beats_of(withp) if b['kind'] == 'photo']
        self.assertEqual(len(photos), 1)
        self.assertEqual(photos[0]['media'], ['kelly.jpg'])
        self.assertEqual(len(beats_of(withp)), len(beats_of(plain)) + 1)
        self.assertEqual(photos[0]['duration_ms'], bd.duration_ms(photos[0]['caption'], False) + bd.PHOTO_MS)


class DatedPhotoAndCountTests(unittest.TestCase):
    ROW = {'file': 'k.jpg', 'caption': 'Visitors on the farm', 'alt': '', 'source': 'Personal photo',
           'date': '1954', 'scope': 'family'}

    def test_dated_photo_is_placed_by_its_year_and_closing_follows(self):
        doc, _ = bd.generate('Cullionboy', 'cullionboy', PLACE, FULL, today=TODAY, dated=[self.ROW])
        bs = beats_of(doc)
        ph = [b for b in bs if b['kind'] == 'photo']
        self.assertEqual(len(ph), 1)
        self.assertEqual(ph[0]['time']['label'], '1954')
        self.assertEqual(ph[0]['evidence']['certainty'], 'stated')
        self.assertEqual(bs[-1]['kind'], 'closing')
        self.assertIn('1954', bs[-1]['caption'])
        self.assertIn('1954', bs[0]['caption'])
        self.assertEqual(bs[-1]['caption'], 'The story reaches 1954 here.')   # no repeated census figure after a later photograph

    def test_undated_or_loose_dates_are_not_placed(self):
        row = dict(self.ROW, date='c. 1950s')
        doc, _ = bd.generate('Cullionboy', 'cullionboy', PLACE, FULL, today=TODAY, dated=[row])
        self.assertFalse([b for b in beats_of(doc) if b['kind'] == 'photo'])

    def test_census_beats_carry_counts(self):
        doc, _ = build(FULL)
        c = next(b for b in beats_of(doc) if b['id'].endswith('census:1911'))
        self.assertEqual(c['counts'], {'people': 72, 'households': 16})


class ParishPhotoTests(unittest.TestCase):
    def test_parish_photograph_rides_on_baptism_beats_only(self):
        evs = FULL + [baptism('A', '1875-06-11', 'Joseph Kelly', 'Thomas Kelly', 'Margaret Carr')]
        doc, _ = bd.generate('Cullionboy', 'cullionboy', PLACE, evs, today=TODAY, parish_files=['church.jpg'])
        for b in beats_of(doc):
            self.assertEqual(b['media'], ['church.jpg'] if b['kind'] == 'baptism' else [] if b['kind'] != 'title' else b['media'])


class TimingTests(unittest.TestCase):
    def test_duration_has_a_floor_and_a_ceiling(self):
        self.assertEqual(bd.duration_ms('Short.', False), bd.MIN_MS)
        self.assertEqual(bd.duration_ms('word ' * 200, False), bd.MAX_MS)

    def test_duration_follows_word_count(self):
        self.assertEqual(bd.duration_ms(' '.join(['w'] * 20), False), 8000)


class HardeningTests(unittest.TestCase):
    """docs/TOWNLAND_STORY_SPEC.md."""

    def inputs(self, events, place=PLACE):
        return {'found': {'rows': [], 'errors': []}, 'notes': [], 'feed': {'skipped': [], 'events': events},
                'args': ('Cullionboy', 'cullionboy', place, events, {}, [], TODAY, [], [], [])}

    def run_build(self, events, place=PLACE, only_story=False, collect=None):
        written = []
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(bd, 'ROOT', Path(tmp)), \
                mock.patch.object(bd, 'collect', collect or (lambda n, t: (self.inputs(events, place), []))), \
                mock.patch.object(bd, 'write_page', mock.Mock(return_value=Path(tmp) / 'docs' / 'x.html')) as page:
            code = bd.build_story('cullionboy', TODAY, only_story=only_story, written=written)
            return code, written, page, (Path(tmp) / 'townlands' / 'cullionboy' / 'records' / 'story.json').is_file()

    def test_a_failure_is_printed_and_never_raised(self):
        def boom(n, t):
            raise KeyError('x')
        code, written, _, _ = self.run_build([], collect=boom)
        self.assertEqual((code, written), (1, []))

    def test_no_coordinates_builds_the_data_but_no_page(self):
        code, written, page, wrote_json = self.run_build(FULL, place={'logainm_id': 1})
        self.assertEqual(code, 0)
        self.assertTrue(wrote_json)
        page.assert_not_called()
        self.assertEqual(len(written), 1)

    def test_with_coordinates_the_page_is_built(self):
        code, written, page, _ = self.run_build(FULL)
        page.assert_called_once()
        self.assertEqual(len(written), 2)

    def test_only_story_writes_nothing_for_a_thin_case(self):
        code, written, page, wrote_json = self.run_build([census(1901, 93, 18)], only_story=True)
        self.assertEqual((code, written, wrote_json), (0, [], False))
        page.assert_not_called()

    def test_only_story_still_writes_a_case_with_a_story(self):
        code, written, _, wrote_json = self.run_build(FULL, only_story=True)
        self.assertTrue(wrote_json)

    def test_a_missing_case_is_reported_not_raised(self):
        self.assertEqual(bd.build_story('no-such-townland', TODAY), 1)

    def test_the_page_is_byte_identical_on_a_rebuild(self):
        a, _ = build(FULL)
        b, _ = build(list(reversed(FULL)))
        self.assertEqual(bd.render_page(a, {'rows': []}), bd.render_page(b, {'rows': []}))
        self.assertEqual(json.dumps(a, ensure_ascii=False, indent=1), json.dumps(b, ensure_ascii=False, indent=1))

    def test_the_outline_goes_into_the_page_and_never_into_the_story(self):
        doc, _ = build(FULL)
        outline = {'type': 'Polygon', 'coordinates': [[[-8.0, 54.6], [-7.9, 54.6], [-7.9, 54.7], [-8.0, 54.6]]]}
        plain = bd.render_page(doc, {'rows': []})
        drawn = bd.render_page(doc, {'rows': []}, outline)
        self.assertNotIn('"outline_credit"', plain)
        self.assertIn('"outline":{"type":"Polygon"', drawn)
        self.assertIn('"outline_credit":"Townland boundaries', drawn)
        self.assertNotIn('outline', json.dumps(doc))
        self.assertEqual(drawn, bd.render_page(doc, {'rows': []}, outline))      # still deterministic


class CheckDocumentTests(unittest.TestCase):
    """The checks that tools/validate.py applies to every committed story.json."""

    def good(self):
        doc, _ = build(FULL)
        return json.loads(json.dumps(doc))

    def problems(self, doc, events=FULL):
        return bd.check_document(doc, events)

    def first(self, doc, kind):
        return next(b for c in doc['chapters'] for b in c['beats'] if b['kind'] == kind)

    def test_a_generated_document_passes(self):
        self.assertEqual(self.problems(self.good()), [])

    def test_wrong_schema_and_missing_keys(self):
        doc = self.good()
        doc['schema'] = 2
        del doc['span']
        got = self.problems(doc)
        self.assertTrue(any('schema' in p for p in got))
        self.assertIn('missing span', got)

    def test_duplicate_ids(self):
        doc = self.good()
        doc['chapters'][-1]['beats'].append(dict(self.first(doc, 'census')))
        self.assertTrue(any('duplicate beat id' in p for p in self.problems(doc)))

    def test_evidence_that_does_not_exist(self):
        doc = self.good()
        self.first(doc, 'census')['evidence']['events'] = ['cullionboy:census:1999']
        self.assertTrue(any('evidence event not found' in p for p in self.problems(doc)))

    def test_a_dash_a_hedge_and_a_loose_number(self):
        doc = self.good()
        b = self.first(doc, 'census')
        for caption, word in ((b['caption'] + ' ' + chr(0x2014), 'dash'), ('There were probably 93 people.', 'hedge'),
                              ('There were 94 people in 1901.', 'not in the evidence')):
            b['caption'] = caption
            self.assertTrue(any(word in p for p in self.problems(doc)), word)

    def test_possibly_only_on_a_possible_beat(self):
        doc = self.good()
        self.first(doc, 'census')['caption'] = 'In 1911, possibly 72 people lived in Cullionboy.'
        self.assertTrue(any('not possible' in p for p in self.problems(doc)))

    def test_beats_out_of_time_order(self):
        doc = self.good()
        doc['chapters'][0]['beats'], doc['chapters'][-1]['beats'] = doc['chapters'][-1]['beats'], doc['chapters'][0]['beats']
        self.assertTrue(any('time order' in p for p in self.problems(doc)))

    def test_an_empty_chapter(self):
        doc = self.good()
        doc['chapters'].append({'id': 'x:ch:y', 'title': 'Y', 'beats': []})
        self.assertTrue(any('empty chapter' in p for p in self.problems(doc)))

    def test_a_thin_case_is_title_and_note_only(self):
        thin, _ = build([census(1901, 93, 18)])
        self.assertEqual(self.problems(thin, [census(1901, 93, 18)]), [])
        del thin['note']
        self.assertTrue(any('needs its note' in p for p in self.problems(thin, [census(1901, 93, 18)])))
        story = self.good()
        self.assertTrue(any('only the title beat' in p for p in self.problems(story, [census(1901, 93, 18)])))


class CensusShapeTests(unittest.TestCase):
    """Cases with few census years and cases with a very large population."""

    def test_two_census_years_make_two_census_beats(self):
        doc, _ = build([census(1911, 72, 16), census(1926, 79, 15)])
        kinds = [b['kind'] for b in beats_of(doc)]
        self.assertEqual(kinds.count('census'), 2)
        self.assertNotIn('change', kinds)
        self.assertNotIn('note', doc)

    def test_a_large_population_passes_every_check(self):
        events = [census(1901, 148, 31), census(1911, 139, 29), census(1926, 147, 30)]
        doc, _ = build(events)
        self.assertEqual(bd.check_document(doc, events), [])
        first = next(b for b in beats_of(doc) if b['kind'] == 'census')
        self.assertIn('148', first['caption'])
        self.assertEqual(first['counts'], {'people': 148, 'households': 31})
        self.assertLessEqual(first['duration_ms'], bd.MAX_MS)


@unittest.skipIf(sync_playwright is None, 'Playwright is not installed')
class LargePopulationPlayerTests(unittest.TestCase):
    def test_every_person_is_a_dot_and_the_card_stays_inside_the_screen(self):
        events = [census(1901, 148, 31), census(1911, 139, 29), census(1926, 147, 30)]
        doc, _ = build(events)
        target = next(b for b in beats_of(doc) if b['kind'] == 'census')['id']
        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
            f = Path(tmp) / 'story.html'
            f.write_text(bd.render_page(doc, {'rows': []}), encoding='utf-8')
            browser = pw.chromium.launch()
            for width in (360, 375, 1440):
                pg = browser.new_page(viewport={'width': width, 'height': 740})
                pg.route('**/*', lambda r: r.abort() if r.request.url.startswith('http') else r.continue_())
                pg.goto(f.as_uri() + '#beat=' + target)
                pg.wait_for_timeout(500)
                self.assertEqual(pg.locator('#dotgrid i').count(), 148, width)
                self.assertLessEqual(pg.evaluate('document.documentElement.scrollWidth'), width, width)
                pg.close()
            browser.close()


@unittest.skipIf(sync_playwright is None, 'Playwright is not installed')
class PhoneRegressionTests(unittest.TestCase):
    """Faults found by the sample page checks (docs/TOWNLAND_STORY_SPEC.md)."""

    PNG = bytes.fromhex('89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360f8cfc0000003010100c9fe92ef0000000049454e44ae426082')

    def load(self, doc, reduced=False, width=375):
        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
            folder = Path(tmp)
            (folder / 'media').mkdir()
            (folder / 'media' / 'view.png').write_bytes(self.PNG)
            (folder / 'story.html').write_text(bd.render_page(doc, {'rows': []}), encoding='utf-8')
            browser = pw.chromium.launch()
            ctx = browser.new_context(viewport={'width': width, 'height': 740},
                                      reduced_motion='reduce' if reduced else 'no-preference')
            pg = ctx.new_page()
            pg.route('**/*', lambda r: r.abort() if r.request.url.startswith('http') else r.continue_())
            pg.goto((folder / 'story.html').as_uri())
            pg.wait_for_timeout(300)
            pg.evaluate('window.scrollTo(200, 0)')
            seen = {'scrollX': pg.evaluate('window.scrollX'), 'play': pg.locator('#play').count(),
                    'year_titles': pg.locator('.card .when').filter(has_text=re.compile(r'\d{4}')).count()}
            browser.close()
        return seen

    def test_a_background_photograph_adds_no_horizontal_scroll(self):
        doc, _ = build(FULL, header=[{'file': 'view.png'}])
        for width in (360, 375, 1440):
            self.assertEqual(self.load(doc, width=width)['scrollX'], 0, width)

    def test_there_is_no_playback_and_no_year_title(self):
        for reduced in (False, True):
            seen = self.load(build(FULL)[0], reduced=reduced)
            self.assertEqual((seen['play'], seen['year_titles']), (0, 0))


CENSUS_ROWS = [
    {'file': 'f1.png', 'scope': 'census', 'year': '1926', 'caption': 'Cullionboy, 1926 census, Form B, page 1 of 2', 'alt': '',
     'source': 'NAI', 'reference': 'STAT/1/8/36/CULLIONBOY/B/1', 'date': '12 May 1926', 'credit': 'nai1926', 'focus': '0.7,0.5'},
    {'file': 'f2.png', 'scope': 'census', 'year': '1926', 'caption': 'Cullionboy, 1926 census, Form B, page 2 of 2', 'alt': '',
     'source': 'NAI', 'reference': 'STAT/1/8/36/CULLIONBOY/B/2', 'date': '12 May 1926', 'credit': 'nai1926', 'focus': '0.7,0.5'},
]


class CensusFormImageTests(unittest.TestCase):
    """The census milestone shows the townland's own census forms and carries the custodian's credit."""

    def test_each_census_year_shows_its_own_forms_when_the_returns_stand_alone(self):
        doc, _ = build(FULL, census_files={'1911': ['old.png'], '1926': ['f1.png', 'f2.png']})
        by_year = {b['time']['label']: b['media'] for b in beats_of(doc) if b['kind'] == 'census'}
        self.assertEqual(by_year['1911'], ['old.png'])
        self.assertEqual(by_year['1926'], ['f1.png', 'f2.png'])
        self.assertEqual(by_year['1901'], [])
        self.assertEqual(bd.check_document(doc, FULL), [])

    def test_the_single_census_milestone_shows_the_forms_of_the_latest_year(self):
        fam = FamilyThreadTests()
        events = [census(1901, 93, 18), census(1911, 72, 16), census(1926, 79, 15), fam.fam_event(1)]
        threads = {'names': {'families': 5, 'census': {}}, 'threads': [fam.thread(1, 'Kelly', [1901, 1911])],
                   'highlights': ['cullionboy:family:01']}
        doc, _ = bd.generate('Cullionboy', 'cullionboy', PLACE, events, today=TODAY, fam=threads,
                             census_files={'1911': ['old.png'], '1926': ['f1.png', 'f2.png']})
        returns = [b for b in beats_of(doc) if b['kind'] == 'census']
        self.assertEqual(len(returns), 1)
        self.assertEqual(returns[0]['media'], ['f1.png', 'f2.png'])

    def test_a_townland_without_forms_is_unchanged(self):
        with_none, _ = build(FULL, census_files={})
        without, _ = build(FULL)
        self.assertEqual(with_none, without)

    def test_the_page_lists_the_credit_of_images_it_uses_and_only_those(self):
        doc, _ = build(FULL, census_files={'1926': ['f1.png', 'f2.png']})
        page = bd.render_page(doc, {'rows': CENSUS_ROWS})
        data = json.loads(page.split('window.STORY_DATA=')[1].split(';</script>')[0])
        self.assertEqual(list(data['credits']), ['nai1926'])
        self.assertIn('Creative Commons Attribution 4.0 International (CC BY 4.0) licence. Please see further',
                      data['credits']['nai1926']['text'])
        self.assertEqual(data['media']['f1.png']['focus'], '0.7,0.5')
        plain, _ = build(FULL)
        data = json.loads(bd.render_page(plain, {'rows': CENSUS_ROWS}).split('window.STORY_DATA=')[1].split(';</script>')[0])
        self.assertEqual(data['credits'], {})

    def test_census_files_are_grouped_by_year_in_page_order(self):
        rows = [dict(CENSUS_ROWS[1]), dict(CENSUS_ROWS[0]), {'file': 'x.jpg', 'scope': 'family'}]
        self.assertEqual(bd.census_files_by_year(rows), {'1926': ['f1.png', 'f2.png']})


@unittest.skipIf(sync_playwright is None, 'Playwright is not installed')
class CensusFormPlayerTests(unittest.TestCase):
    PNG = PhoneRegressionTests.PNG

    def run_page(self, width, script, events=FULL, fam=None):
        if fam is None:
            doc, _ = build(events, census_files={'1926': ['f1.png', 'f2.png']})
        else:
            doc, _ = bd.generate('Cullionboy', 'cullionboy', PLACE, events, today=TODAY, fam=fam,
                                 census_files={'1926': ['f1.png', 'f2.png']})
        target = next(b['id'] for b in beats_of(doc) if b['kind'] == 'census' and b.get('media'))
        errors = []
        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
            folder = Path(tmp)
            (folder / 'media').mkdir()
            for f in ('f1.png', 'f2.png'):
                (folder / 'media' / f).write_bytes(self.PNG)
            (folder / 'story.html').write_text(bd.render_page(doc, {'rows': CENSUS_ROWS}), encoding='utf-8')
            browser = pw.chromium.launch()
            pg = browser.new_page(viewport={'width': width, 'height': 740})
            pg.on('pageerror', lambda e: errors.append(str(e)))
            pg.route('**/*', lambda r: r.abort() if r.request.url.startswith('http') else r.continue_())
            pg.goto((folder / 'story.html').as_uri() + '#beat=' + target)
            pg.wait_for_timeout(1500)
            out = script(pg)
            browser.close()
        self.assertEqual(errors, [])
        return out

    def test_the_dots_are_the_first_page_and_a_swipe_turns_to_the_forms_and_back(self):
        def script(pg):
            def swipe(dx):
                pg.evaluate("""dx => { const st = document.querySelector('.stage'), r = st.getBoundingClientRect(),
                    y = r.top + r.height / 2, x = r.left + r.width / 2;
                    const t = c => new Touch({identifier: 1, target: st, clientX: c, clientY: y});
                    st.dispatchEvent(new TouchEvent('touchstart', {touches: [t(x)], changedTouches: [t(x)], bubbles: true}));
                    st.dispatchEvent(new TouchEvent('touchend', {touches: [], changedTouches: [t(x + dx)], bubbles: true})); }""", dx)
                pg.wait_for_timeout(300)
            on = lambda: pg.evaluate("document.getElementById('photo').classList.contains('on')")
            seen = {'start_on': on(), 'dots': pg.locator('.dotcol').count(), 'heads': pg.locator('.dotcol i.hd').count()}
            swipe(-120); seen['after1'] = (on(), pg.locator('#pnum').inner_text())
            swipe(-120); seen['after2'] = pg.locator('#pnum').inner_text()
            swipe(120); swipe(120); seen['back'] = on()
            pg.locator('#pips b').nth(1).click(); seen['button'] = on()
            pg.click('#pprev'); seen['prev'] = on()
            pg.locator('.hh i').first.click(); seen['picked'] = pg.locator('.dotgrid.pick').count()
            return seen
        fam_tests = FamilyThreadTests()
        events = [dict(census(1901, 6, 3), household_sizes=[1, 2, 3]),
                  dict(census(1911, 6, 3), household_sizes=[2, 2, 2]), census(1926, 4, 2), fam_tests.fam_event(1)]
        fam = {'names': {'families': 5, 'census': {}}, 'threads': [fam_tests.thread(1, 'Kelly', [1901, 1911])],
               'highlights': ['cullionboy:family:01']}
        s = self.run_page(360, script, events, fam)
        self.assertFalse(s['start_on'])                       # opens on the people, not the form
        self.assertEqual((s['dots'], s['heads']), (3, 6))   # a head for each household of 1901 and 1911
        self.assertEqual(s['after1'], (True, 'Page 1 of 2'))
        self.assertEqual(s['after2'], 'Page 2 of 2')
        self.assertFalse(s['back'])
        self.assertTrue(s['button'] and not s['prev'])
        self.assertEqual(s['picked'], 1)

    def test_a_head_of_household_or_its_dots_open_the_household(self):
        def people(*names):
            return [{'r': 'Head of Family' if n == 0 else 'Son', 'f': f, 's': 'Kelly', 'a': 40 - n} for n, f in enumerate(names)]
        def heads(*homes):
            return [{'h': h, 'f': m[0]['f'], 's': 'Kelly', 'a': 40, 'members': m} for h, m in enumerate(homes, 1)]
        events = [dict(census(1901, 3, 2), household_sizes=[2, 1], heads=heads(people('Hugh', 'John'), people('Owen'))),
                  dict(census(1911, 2, 2), household_sizes=[1, 1], heads=heads(people('Neil'), people('Con')))]

        def script(pg):
            names = lambda: pg.locator('#sheet tr td:nth-child(2)').all_inner_texts()
            pg.locator('.hh i').first.click()
            seen = {'from_dots': names()}
            pg.click('.sback')
            seen['heads'] = names()
            pg.locator('#sheet tr.pickable').nth(1).click()
            seen['from_list'] = names()
            return seen
        fam_tests = FamilyThreadTests()
        events.append(fam_tests.fam_event(1))
        fam = {'names': {'families': 5, 'census': {}}, 'threads': [fam_tests.thread(1, 'Kelly', [1901, 1911])],
               'highlights': ['cullionboy:family:01']}
        for width in (360, 1440):
            s = self.run_page(width, script, events, fam)
            self.assertEqual(s['from_dots'], ['Hugh Kelly', 'John Kelly'])
            self.assertEqual(s['heads'], ['Hugh Kelly', 'Owen Kelly'])
            self.assertEqual(s['from_list'], ['Owen Kelly'])

    def test_pages_zoom_and_credits_work_and_the_page_never_scrolls_sideways(self):
        def script(pg):
            seen = {'num': pg.locator('#pnum').inner_text(), 'credit': pg.locator('#pcredtext').inner_text(),
                    'prev_off': pg.locator('#pprev').is_disabled()}
            pg.click('#pnext')
            seen['num2'] = pg.locator('#pnum').inner_text()
            seen['src2'] = pg.get_attribute('#photoimg', 'src')
            seen['next_off'] = pg.locator('#pnext').is_disabled()
            pg.click('#photolink')                              # a tap on the form opens the zoom, not a new tab
            seen['zoom'] = pg.locator('#zoom').is_visible()
            pg.keyboard.press('Escape')
            seen['zoom_closed'] = pg.locator('#zoom').is_hidden()
            seen['credit_href'] = pg.get_attribute('#pcredbtn', 'href')
            pg.click('#footbtn')
            seen['credits'] = pg.locator('#credlist').inner_text()
            seen['credits_open'] = pg.locator('#credits').is_visible()
            pg.keyboard.press('Escape')
            seen['credits_closed'] = pg.locator('#credits').is_hidden()
            seen['scrollW'] = pg.evaluate('document.documentElement.scrollWidth')
            return seen
        for width in (360, 1440):
            s = self.run_page(width, script)
            self.assertEqual((s['num'], s['num2']), ('Page 1 of 2', 'Page 2 of 2'), width)
            self.assertTrue(s['prev_off'] is True and s['next_off'] is True, width)
            self.assertEqual(s['src2'], 'media/f2.png', width)
            self.assertIn('CC BY 4.0', s['credit'], width)
            self.assertEqual(s['credit_href'], 'credits.html', width)
            self.assertTrue(s['zoom'] and s['zoom_closed'] and s['credits_open'] and s['credits_closed'], width)
            self.assertIn('Please see further here.', s['credits'], width)
            self.assertIn('Images converted and resized for display.', s['credits'], width)
            self.assertLessEqual(s['scrollW'], width, width)


class PrintedPageZoomTests(unittest.TestCase):
    def test_only_a_griffiths_page_is_marked_to_enlarge(self):
        doc = {'townland': 'Alpha', 'chapters': [{'beats': []}]}
        rows = [{'file': 'g.jpg', 'scope': 'griffiths'}, {'file': 'p.jpg', 'scope': 'townland'}]
        media = json.loads(bd._payload(doc, {'rows': rows}))['media']
        self.assertEqual(media['g.jpg']['zoom'], 'page')
        self.assertNotIn('zoom', media['p.jpg'])


@unittest.skipIf(sync_playwright is None, 'Playwright is not installed')
class ThinPlayerTests(unittest.TestCase):
    """For a case with no story the player shows the title card and the note and nothing to play."""

    def page(self, doc):
        errors = []
        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
            f = Path(tmp) / 'story.html'
            f.write_text(bd.render_page(doc, {'rows': []}), encoding='utf-8')
            browser = pw.chromium.launch()
            pg = browser.new_page(viewport={'width': 375, 'height': 700})
            pg.on('pageerror', lambda e: errors.append(str(e)))
            pg.route('**/*', lambda r: r.abort() if r.request.url.startswith('http') else r.continue_())
            pg.goto(f.as_uri())
            pg.wait_for_timeout(300)
            seen = {'note': pg.locator('.card.cur .note').count(), 'caption': pg.locator('.card.cur .caption').inner_text(),
                    'controls': pg.locator('#next').is_visible(), 'ribbon': pg.locator('#ribbon').is_visible()}
            browser.close()
        return seen, errors

    def test_a_thin_case_shows_the_note_and_no_controls(self):
        doc, _ = build([census(1901, 93, 18)])
        seen, errors = self.page(doc)
        self.assertEqual(errors, [])
        self.assertEqual(seen['note'], 1)
        self.assertFalse(seen['controls'])
        self.assertFalse(seen['ribbon'])

    def test_a_case_with_no_events_at_all_shows_the_title(self):
        doc, _ = build([])
        seen, errors = self.page(doc)
        self.assertEqual(errors, [])
        self.assertIn('Cullionboy', seen['caption'])
        self.assertEqual(seen['note'], 1)

    def test_a_case_with_a_story_keeps_its_controls(self):
        seen, errors = self.page(build(FULL)[0])
        self.assertEqual(errors, [])
        self.assertEqual(seen['note'], 0)
        self.assertTrue(seen['controls'])



class EstateEventTests(unittest.TestCase):
    """events.estate_events reads the normalised estate observations for a case."""

    def write_estate(self, tmp):
        """A made-up estate file: two dated sources for the case 'alpha' (1825 with no rents, 1831 with rents)."""
        import csv
        cols = ['source_date', 'source', 'holding_id', 'forename_as_written', 'surname_as_written',
                'yearly_rent', 'notes', 'interpreted_surname']
        rows = [('1825', 'Map', '1', 'Anna', 'Zzalpha', '', '', 'Zzalpha'),
                ('1825', 'Map', '1', 'Brid', 'Zzbeta', '', '', 'Zzbeta'),
                ('1825', 'Map', '2', 'Cian', 'Zzgamma', '', 'part', 'Zzgamma'),
                ('1831', 'Rental', '1', 'Anna', 'Zzalpha', '6 18 0', '', 'Zzalpha'),
                ('1831', 'Rental', '2', 'Cian', 'Zzgamma', '1 2 0', '', 'Zzgamma')]
        with open(Path(tmp) / 'alpha_holdings_observations.csv', 'w', encoding='utf-8', newline='') as fh:
            w = csv.writer(fh)
            w.writerow(cols)
            w.writerows(rows)

    def test_estate_events_are_one_per_dated_source_with_their_rows(self):
        from tools import events as bt
        with tempfile.TemporaryDirectory() as tmp:
            self.write_estate(tmp)
            with mock.patch.object(bt, 'ESTATE_DIR', Path(tmp)):
                evs = bt.estate_events(Path(tmp) / 'alpha', 'Alpha')
        self.assertEqual([e['date']['label'] for e in evs], ['1825', '1831'])
        self.assertEqual((evs[0]['estate']['holdings'], evs[0]['estate']['tenants']), (2, 3))
        self.assertEqual((evs[1]['estate']['holdings'], evs[1]['estate']['tenants']), (2, 2))
        self.assertEqual(evs[0]['estate']['rows'][0]['name'], 'Anna Zzalpha')
        self.assertEqual(evs[1]['estate']['rows'][0]['rent'], '6 18 0')

    def test_estate_beats_carry_the_transcription(self):
        from tools import events as bt
        import tools.build_story as bs
        with tempfile.TemporaryDirectory() as tmp:
            self.write_estate(tmp)
            with mock.patch.object(bt, 'ESTATE_DIR', Path(tmp)):
                evs = bt.estate_events(Path(tmp) / 'alpha', 'Alpha')
        t = bs.estate_transcript(evs[0])
        self.assertEqual(t['refhead'], 'Holding')
        self.assertEqual(t['renthead'], '')
        t2 = bs.estate_transcript(evs[1])
        self.assertEqual(t2['renthead'], 'Yearly rent')

    def test_griffiths_and_family_census_beats_carry_a_names_panel(self):
        import tools.build_story as bs
        place = {'townland': 'alpha', 'name': 'Alpha'}
        ev = dict(valuation(), griffiths_rows={'refhead': 'Plot', 'credit': 'A made-up credit.', 'rows': [{'ref': '1', 'name': 'Zzalpha'}]})
        val = bs.valuation_beat(ev, place)
        self.assertEqual([r['name'] for r in val['transcript']['rows']], ['Zzalpha'])
        self.assertEqual(val['transcript']['renthead'], '')
        both = bs.valuation_beat(ev, place, media=['page.jpg'])
        self.assertEqual((both['media'], both['transcript']), (['page.jpg'], val['transcript']))
        cen = dict(census(1901, 3, 1), households=[[{'r': 'Head', 'f': 'Pat', 's': 'Zzalpha', 'a': 40}]])
        thread = {'id': 'alpha:family:01', 'key': 'zzalpha', 'label': 'Zzalpha'}
        cen['id'] = 'alpha:familycensus:zzalpha:1901'
        cen['groups'] = [('one', ['Pat Zzalpha'])]
        b = bs.family_census_beat(cen, place, thread)
        self.assertEqual(b['transcript']['renthead'], 'Age')
        self.assertTrue(any(r['ref'].startswith('Head') for r in b['transcript']['rows']))

    def test_census_overview_lists_the_heads_of_household_for_each_return(self):
        def head(n, sur):
            return {'f': 'Pat', 's': sur, 'a': 40, 'members': []}
        e1 = dict(census(1901, 5, 2), heads=[head(1, 'Zzalpha'), head(2, 'Zzbeta')])
        e2 = dict(census(1911, 3, 1), heads=[head(1, 'Zzalpha')])
        b = bd.census_returns_beat([e1, e2], {'townland': 'alpha', 'name': 'Alpha'})
        self.assertEqual(len(b['lists']), len(b['counts']['returns']))
        for lst, r in zip(b['lists'], b['counts']['returns']):
            self.assertEqual(len(lst['rows']), r['households'])

    def test_a_case_without_estate_records_has_none(self):
        from tools import events as bt
        self.assertEqual(bt.estate_events(bt.ROOT / 'townlands' / 'cullionboy', 'Cullionboy'), [])


class OverlayBeatTests(unittest.TestCase):
    """The 1825 map sketch laid over the modern outline (tools/lough_overlay.py) is a beat of its own."""

    def test_an_estate_beat_with_a_sketch_makes_an_overlay_beat(self):
        import tools.build_story as bs
        ov = {'year': '1825', 'file': 'sketch-overlay.png', 'credit': 'A made-up credit.',
              'bounds': {'south': 54.67, 'west': -8.03, 'north': 54.69, 'east': -8.01}}
        place = {'townland': 'alpha', 'name': 'Alpha'}
        b = bs.overlay_beat(estate(1825, 17, 22), place, ov)
        self.assertEqual(b['id'], 'alpha:beat:estate:1825-map')
        self.assertEqual(b['overlay']['file'], 'sketch-overlay.png')
        self.assertEqual(b['overlay']['bounds'], [[54.67, -8.03], [54.69, -8.01]])
        self.assertEqual(b['media'], [])
        self.assertNotIn('\u2014', b['caption'])

    def test_a_case_without_a_sketch_has_no_overlay(self):
        import tools.build_story as bs
        self.assertIsNone(bs.load_overlay('cullionboy'))


class FamilyBeatTests(unittest.TestCase):
    """Family beats are the rows of the authored family beats file. There is no approval step (the user, 2026-12-19)."""

    def test_family_beats_follow_the_valuation(self):
        doc, _ = build([estate(1825, 17, 22), family(1), family(2, 'The Thomas family held ground in 1825.')] + FULL)
        beats = beats_of(doc)
        fams = [b for b in beats if b['kind'] == 'family']
        self.assertEqual(len(fams), 2)
        self.assertTrue(all(b['evidence']['certainty'] == 'stated' for b in fams))
        kinds = [b['kind'] for b in beats]
        self.assertLess(kinds.index('valuation'), kinds.index('family'))
        self.assertEqual(doc['chapters'][[c['id'] for c in doc['chapters']].index('cullionboy:ch:families')]['title'],
                         'The families of Cullionboy')

    def test_every_family_beats_row_makes_an_event(self):
        from tools import events as bt
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'alpha_family_beats.csv').write_text(
                'sort,families,caption\n'
                '1855-01-01,Zzalpha,The Zzalpha family held land.\n'
                '1855-01-02,Zzbeta;Zzgamma,Two families shared a holding.\n', encoding='utf-8')
            with mock.patch.object(bt, 'ASSOC_DIR', Path(tmp)):
                evs = bt.family_events(Path(tmp) / 'alpha', 'Alpha')
        self.assertEqual([e['id'] for e in evs], ['alpha:family:01', 'alpha:family:02'])
        self.assertEqual(evs[1]['title'], 'The Zzbeta and Zzgamma families')
        self.assertEqual(evs[0]['text'], 'The Zzalpha family held land.')

    def test_a_case_without_a_family_beats_file_has_none(self):
        from tools import events as bt
        self.assertEqual(bt.family_events(bt.ROOT / 'townlands' / 'cullionboy', 'Cullionboy'), [])


class FootnoteAndExploreTests(unittest.TestCase):
    """The footnotes name third-party sources only, and the Explore button has a hub to open (the user, 2026-11-25)."""

    def setUp(self):
        self.events = [estate(1825, 17, 22), family(1), family(2, 'The Thomas family held ground in 1825.')] + FULL
        self.events[1]['title'] = 'The Gildea family'
        self.events[2]['title'] = 'The Mullen and Monaghan families'
        self.fam = told('Gildea', 'Mullen and Monaghan')
        self.doc, _ = build(self.events, fam=self.fam)
        self.events += [t['presence'] for t in self.fam['threads']]

    def test_a_family_beat_names_the_records_it_joins_not_the_crosswalk(self):
        src = bd.page_sources(self.doc, self.events)['cullionboy:family:01']
        labels = [r['label'] for r in src]
        self.assertEqual(labels, ['Estate', "Griffith's"])
        self.assertNotIn('Crosswalk', labels)

    def test_a_census_year_is_named_only_where_the_text_speaks_of_it(self):
        events = [dict(e) for e in self.events]
        events[1]['text'] = 'The Gildeas had two households in 1901.'
        src = bd.page_sources(self.doc, events)['cullionboy:family:01']
        self.assertEqual([r['label'] for r in src], ['Estate', "Griffith's", 'NAI'])

    def test_the_page_carries_sources_and_the_explore_hub(self):
        page = bd.render_page(self.doc, {'rows': []}, events=self.events)
        self.assertIn('"sources":', page)
        self.assertIn('"explore":', page)
        data = json.loads(page.split('window.STORY_DATA=', 1)[1].split(';</script>', 1)[0])
        found = data['explore']['destinations']
        self.assertEqual([d['label'] for d in found if d['type'] == 'family'], ['Gildea', 'Mullen and Monaghan'])
        self.assertIn('Census returns together', [d['label'] for d in found])
        beat_ids = {b['id'] for b in beats_of(self.doc)}
        self.assertTrue(all(i in beat_ids for d in found for i in d['beats']))

    def test_the_story_file_is_not_changed_by_the_page_data(self):
        before = json.dumps(self.doc, sort_keys=True)
        bd.render_page(self.doc, {'rows': []}, events=self.events)
        self.assertEqual(json.dumps(self.doc, sort_keys=True), before)

    def test_the_player_shows_no_internal_process(self):
        html = (bd.ROOT / 'engine' / 'story.html').read_text(encoding='utf-8')
        self.assertNotIn("'Basis: '", html)
        self.assertNotIn('crosswalk', html.lower())


@unittest.skipIf(sync_playwright is None, 'Playwright is not installed')
class ExplorePlayerTests(unittest.TestCase):
    def test_explore_opens_the_hub_and_a_choice_moves_the_story(self):
        events = [estate(1825, 17, 22), family(1), family(2, 'The Thomas family held ground in 1825.')] + FULL
        events[1]['title'], events[2]['title'] = 'The Gildea family', 'The Thomas family'
        fam = told('Gildea', 'Thomas')
        doc, _ = build(events, fam=fam)
        events += [t['presence'] for t in fam['threads']]
        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
            f = Path(tmp) / 'story.html'
            f.write_text(bd.render_page(doc, {'rows': []}, events=events), encoding='utf-8')
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={'width': 390, 'height': 800}, reduced_motion='reduce')
            page.goto('file://' + str(f))
            page.wait_for_timeout(300)
            self.assertEqual(page.locator('#explore, .controls').count(), 0)   # no button row under the timeline
            self.assertEqual(page.locator('.timebar > #prev, .timebar > #next').count(), 2)
            self.assertEqual(page.locator('#mode').count(), 0)         # no Paused or Playing label (DECISIONS.md, 2026-12-01)
            self.assertFalse(page.is_visible('#head'))                 # no year pill on the timeline, the year is on the card
            shown = set()
            for _ in range(40):
                if page.is_visible('#hub'):
                    break
                shown.add(page.evaluate("document.querySelector('.card.cur').textContent"))
                page.keyboard.press('ArrowRight')
            self.assertTrue(page.is_visible('#hub'))
            self.assertFalse(any('The story reaches' in x for x in shown))   # no closing card: the panel opens at the end
            page.keyboard.press('Escape')
            self.assertFalse('The story reaches' in page.evaluate("document.querySelector('.card.cur').textContent"))
            page.keyboard.press('ArrowRight')
            self.assertTrue(page.is_visible('#hub'))
            page.locator('#hubgroups .chip[data-type="family"]').nth(1).click()
            self.assertFalse(page.is_visible('#hub'))
            self.assertIn('familyhead%3A02', page.evaluate('location.hash'))
            for _ in range(10):                                        # to the end of the family's arc
                if page.locator('.card.cur .explore-more').is_visible():
                    break
                page.keyboard.press('ArrowRight')
            page.locator('.card.cur .explore-more').click()
            self.assertTrue(page.is_visible('#hub'))
            browser.close()

    def test_a_story_with_only_census_returns_still_has_a_records_hub(self):
        doc, _ = build([census(1901, 93, 18), census(1911, 72, 16)])
        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
            f = Path(tmp) / 'story.html'
            f.write_text(bd.render_page(doc, {'rows': []}, events=[census(1901, 93, 18), census(1911, 72, 16)]), encoding='utf-8')
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={'width': 390, 'height': 800}, reduced_motion='reduce')
            page.goto('file://' + str(f))
            page.wait_for_timeout(300)
            for _ in range(40):
                if page.is_visible('#hub'):
                    break
                page.keyboard.press('ArrowRight')
            self.assertEqual(page.locator('#hubgroups .chip[data-type="family"]').count(), 0)
            self.assertEqual(page.locator('#hubgroups .chip').all_inner_texts(), ['Census returns together'])
            browser.close()


class FamilyThreadTests(unittest.TestCase):
    """The per-family rewind (TOWNLAND_STORY_SPEC)."""

    def fam_event(self, n, year=1855):
        return {'id': f'cullionboy:family:{n:02d}', 'type': 'family', 'milestone': False,
                'date': {'kind': 'year', 'label': str(year), 'iso': str(year)}, 'sort': f'{year}-01-01',
                'approximate_sort': True, 'title': 'The Kelly family', 'text': 'The Kellys held land in 1825.',
                'people': [], 'media': [], 'association': {'basis': 'authored_family_beat', 'label': ''}}

    def thread(self, n, label, years):
        fid = f'cullionboy:family:{n:02d}'
        evs = [{'id': f'cullionboy:familycensus:{n:02d}:{y}', 'type': 'family_census', 'milestone': False,
                'date': {'kind': 'year', 'label': str(y), 'iso': str(y)}, 'sort': f'{y}-01-01',
                'approximate_sort': True, 'title': 'x', 'text': f'1 {label} household, headed by Hugh.',
                'people': [], 'media': [], 'groups': [(label, ['Hugh'])],
                'association': {'basis': 'census_surname', 'label': ''},
                'source': {'label': 'Census', 'url': '', 'reference': str(y)}} for y in years]
        pres = {'id': f'cullionboy:familypresence:{n:02d}', 'type': 'family_presence', 'milestone': False,
                'date': {'kind': 'range', 'label': '1825 to 1911', 'iso': '1825'}, 'sort': '1825-01-01',
                'approximate_sort': True, 'title': f'The {label} family in the records', 'text': 'In the records from 1825 to 1911.',
                'people': [], 'media': [], 'first': 1825, 'last': 1911}
        return {'id': fid, 'label': label, 'labels': [label], 'presence': pres, 'start_sort': '1825-01-01', 'span': 100,
                'sources': 3, 'households': len(years), 'events': evs}

    def make(self):
        events = [census(1901, 93, 18), census(1911, 72, 16), self.fam_event(1), self.fam_event(2)]
        fam = {'names': {'families': 5, 'census': {'1901': ['Kelly', 'Sweeny']}},
               'threads': [self.thread(1, 'Kelly', [1901, 1911]), self.thread(2, 'Sweeny', [1911])],
               'highlights': ['cullionboy:family:01']}
        doc, _ = bd.generate('Cullionboy', 'cullionboy', PLACE, events, today=TODAY, fam=fam)
        return doc, [b for c in doc['chapters'] for b in c['beats']], events, fam

    def test_the_townland_story_ends_at_the_closing_card_and_families_follow_as_tracks(self):
        _, beats, _, _ = self.make()
        close = [b['kind'] for b in beats].index('closing')
        self.assertTrue(all(not b.get('thread') for b in beats[:close + 1]))
        self.assertTrue(all(b.get('thread') for b in beats[close + 1:]))
        order = list(dict.fromkeys(b['thread']['id'][-2:] for b in beats[close + 1:]))
        self.assertEqual(order, ['01', '02'])          # the highlighted family is listed first

    def test_each_family_has_its_own_chapter_and_time_order_holds_per_track(self):
        doc, beats, events, fam = self.make()
        self.assertIn('The Kelly family', [c['title'] for c in doc['chapters']])
        extra = [e for t in fam['threads'] for e in t['events'] + [t['presence']]]
        self.assertEqual(bd.check_document(doc, events + extra, 5), [])

    def test_a_thread_out_of_order_is_caught(self):
        doc, beats, events, fam = self.make()
        mine = [b for b in beats if (b.get('thread') or {}).get('id', '').endswith('01')]
        mine[0]['time']['sort'], mine[-1]['time']['sort'] = '1926-01-01', '1855-01-01'
        extra = [e for t in fam['threads'] for e in t['events'] + [t['presence']]]
        self.assertTrue(any('time order' in p for p in bd.check_document(doc, events + extra, 5)))

    def test_the_title_names_the_families_and_the_milestones_name_surnames(self):
        _, beats, _, _ = self.make()
        self.assertIn('its five families', beats[0]['caption'])
        census_beat = next(b for b in beats if b['kind'] == 'census')
        self.assertEqual(census_beat['time']['label'], '1901 to 1911')
        self.assertIn('The censuses of 1901 and 1911 counted 93 and 72 people', census_beat['caption'])
        self.assertIn('Heads of household included Kelly and Sweeny.', census_beat['caption'])
        self.assertEqual(sum(1 for x in beats if x['kind'] == 'census'), 1)

    def test_the_register_is_one_milestone_and_its_baptisms_join_their_family(self):
        bap = {'id': 'cullionboy:baptism:B1', 'type': 'baptism', 'milestone': False,
               'date': {'kind': 'exact', 'label': '9 June 1873', 'iso': '1873-06-09'}, 'sort': '1873-06-09',
               'title': 'Baptism of Anne Kelly', 'text': 'Father: Hugh Kelly.', 'media': [],
               'people': [{'name': 'Anne Kelly', 'role': 'child baptised'}, {'name': 'Hugh Kelly', 'role': 'father'}],
               'association': {'basis': 'page_place', 'label': ''},
               'source': {'label': 'Register', 'url': '', 'reference': 'B1'}}
        reg = {'id': 'cullionboy:register:x', 'type': 'register', 'milestone': False, 'baptisms': 4, 'marriages': 0,
               'marriages_placed': False, 'date': {'kind': 'range', 'label': '1873 to 1876', 'iso': '1873'},
               'sort': '1873-01-01', 'title': 'Register', 'text': '4 baptisms naming Cullionboy, 1873 to 1876.',
               'people': [], 'media': [], 'association': {'basis': 'page_place', 'label': ''},
               'source': {'label': 'Register', 'url': '', 'reference': 'x'}}
        events = [census(1901, 93, 18), census(1911, 72, 16), self.fam_event(1), bap]
        t = self.thread(1, 'Kelly', [1901]); t['spellings'] = ['kelly']
        fam = {'names': {'families': 5}, 'threads': [t], 'highlights': [t['id']], 'register': reg}
        doc, _ = bd.generate('Cullionboy', 'cullionboy', PLACE, events, today=TODAY, fam=fam)
        beats = [x for c in doc['chapters'] for x in c['beats']]
        r = next(x for x in beats if x['kind'] == 'register')
        self.assertIn('four baptisms at Cullionboy between 1873 and 1876', r['caption'])
        self.assertIn('marriage entries give no townland', r['caption'])
        self.assertIsNone(r.get('thread'))
        mine = next(x for x in beats if x['kind'] == 'baptism')
        self.assertEqual(mine['thread']['label'], 'Kelly')

    def test_the_title_comes_before_the_register_in_a_story_with_no_valuation(self):
        bap = {'id': 'aghlem:baptism:B1', 'type': 'baptism', 'milestone': False,
               'date': {'kind': 'exact', 'label': '1 February 1874', 'iso': '1874-02-01'}, 'sort': '1874-02-01',
               'title': 'Baptism of Anne Kelly', 'text': 'Father: Hugh Kelly.', 'media': [],
               'people': [{'name': 'Anne Kelly', 'role': 'child baptised'}, {'name': 'Hugh Kelly', 'role': 'father'}],
               'association': {'basis': 'page_place', 'label': ''},
               'source': {'label': 'Register', 'url': '', 'reference': 'B1'}}
        reg = {'id': 'aghlem:register:x', 'type': 'register', 'milestone': False, 'baptisms': 1, 'marriages': 0,
               'marriages_placed': False, 'date': {'kind': 'range', 'label': '1874 to 1875', 'iso': '1874'},
               'sort': '1874-01-01', 'title': 'Register', 'text': '1 baptism naming Aghlem.',
               'people': [], 'media': [], 'association': {'basis': 'page_place', 'label': ''},
               'source': {'label': 'Register', 'url': '', 'reference': 'x'}}
        fam = {'names': {'families': 2}, 'threads': [], 'highlights': [], 'register': reg}
        doc, _ = bd.generate('Aghlem', 'aghlem', PLACE, [bap, census(1901, 61, 14), census(1911, 62, 10)], today=TODAY, fam=fam)
        beats = [x for c in doc['chapters'] for x in c['beats']]
        self.assertEqual([b['kind'] for b in beats][:2], ['title', 'register'])

    def test_the_hub_lists_the_families_by_thread(self):
        doc, _, _, _ = self.make()
        found = [d for d in bd.explore_block(doc)['destinations'] if d['type'] == 'family']
        self.assertEqual([d['label'] for d in found], ['Kelly', 'Sweeny'])

    def test_each_family_opens_with_a_header_slide(self):
        doc, beats, events, fam = self.make()
        self.assertNotIn('familyintro', [b['kind'] for b in beats])
        heads = [b for b in beats if b['kind'] == 'familyhead']
        self.assertEqual(len(heads), 2)
        self.assertEqual(heads[0]['caption'], 'The Kelly family appear in the records from 1825 to 1911.')
        self.assertEqual(heads[0]['time']['label'], 'The Kelly family')
        story = next(b for b in beats if b['kind'] == 'family' and b['thread']['label'] == 'Kelly')
        self.assertEqual(story['time']['label'], 'The Kelly family')
        extra = [e for t in fam['threads'] for e in t['events'] + [t['presence']]]
        self.assertEqual(bd.check_document(doc, events + extra, 5), [])


class AutoFamilyTests(unittest.TestCase):
    """A townland with no authored family beats still has a family for each surname (DECISIONS.md, 2026-11-27)."""

    def head(self, sur, first, house):
        return {'h': house, 's': sur, 'f': first, 'a': 40, 'x': 'M', 'r': 'Head', 'm': '', 'o': '', 'i': 0, 'ref': 'r'}

    def families(self, census_rows):
        import tempfile, json
        from pathlib import Path
        from tools import story_families as sf
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / 'alpha'
            (base / 'records').mkdir(parents=True)
            (base / 'records' / 'census.json').write_text(json.dumps(census_rows), encoding='utf-8')
            return sf.threads(base, 'alpha')

    def test_every_surname_that_heads_a_household_is_a_family(self):
        found = self.families({'1901': [self.head('Boyle', 'John', 1), self.head('Gallagher', 'Ann', 2)],
                               '1911': [self.head('Boyle', 'John', 1)]})
        self.assertEqual([t['label'] for t in found], ['Boyle', 'Gallagher'])
        boyle = found[0]
        self.assertTrue(boyle['auto'])
        self.assertEqual([e['date']['label'] for e in boyle['events']], ['1901', '1911'])
        self.assertEqual((boyle['presence']['first'], boyle['presence']['last']), (1901, 1911))
        self.assertEqual(boyle['households'], 2)

    def test_unverified_spellings_stay_separate_families(self):
        found = self.families({'1901': [self.head('Zzalpha', 'Pat', 1), self.head('Zzalfa', 'Joe', 2)]})
        self.assertEqual(sorted(t['label'] for t in found), ['Zzalfa', 'Zzalpha'])

    def test_a_family_with_only_the_census_is_told_by_a_header_and_its_households(self):
        events = [census(1901, 61, 14), census(1911, 62, 10), census(1926, 41, 9)]
        found = self.families({'1901': [self.head('Boyle', 'John', 1)], '1911': [self.head('Boyle', 'John', 1)],
                               '1926': [self.head('Boyle', 'John', 1)]})
        fam = {'names': {'families': 1}, 'threads': found, 'highlights': [found[0]['id']], 'register': None}
        doc, _ = bd.generate('Alpha', 'alpha', PLACE, events, today=TODAY, fam=fam)
        kinds = [x['kind'] for c in doc['chapters'] for x in c['beats']]
        self.assertEqual(kinds.count('familyhead'), 1)
        self.assertEqual(kinds.count('familycensus'), 3)
        self.assertEqual(kinds.count('census'), 1)          # one milestone for the three returns
        milestone = next(x for c in doc['chapters'] for x in c['beats'] if x['kind'] == 'census')
        self.assertEqual([r['people'] for r in milestone['counts']['returns']], [61, 62, 41])

    def test_form_images_come_after_the_dots_on_the_milestone(self):
        events = [census(1901, 61, 14), census(1911, 62, 10)]
        found = self.families({'1901': [self.head('Boyle', 'John', 1)], '1911': [self.head('Boyle', 'John', 1)]})
        fam = {'names': {'families': 1}, 'threads': found, 'highlights': [found[0]['id']], 'register': None}
        doc, _ = bd.generate('Alpha', 'alpha', PLACE, events, today=TODAY, fam=fam, census_files={'1911': ['form.jpg']})
        milestone = next(x for c in doc['chapters'] for x in c['beats'] if x['kind'] == 'census')
        self.assertEqual(milestone['media'], ['form.jpg'])
        self.assertEqual([r['people'] for r in milestone['counts']['returns']], [61, 62])   # the dots stay, the form is the next page

    def test_each_return_carries_its_household_sizes_when_they_add_up(self):
        good = dict(census(1901, 6, 3), household_sizes=[1, 2, 3])
        short = dict(census(1911, 6, 3), household_sizes=[1, 2])            # does not match: plain dots, never a wrong grouping
        found = self.families({'1901': [self.head('Boyle', 'John', 1)], '1911': [self.head('Boyle', 'John', 1)]})
        fam = {'names': {'families': 1}, 'threads': found, 'highlights': [found[0]['id']], 'register': None}
        doc, _ = bd.generate('Alpha', 'alpha', PLACE, [good, short], today=TODAY, fam=fam)
        milestone = next(x for c in doc['chapters'] for x in c['beats'] if x['kind'] == 'census')
        first, second = milestone['counts']['returns']
        self.assertEqual(first['sizes'], [1, 2, 3])
        self.assertNotIn('sizes', second)

    def test_census_events_list_the_people_in_each_household_in_order(self):
        import tempfile, pathlib
        from tools import events as ev
        with tempfile.TemporaryDirectory() as d:
            base = pathlib.Path(d); (base / 'records').mkdir()
            rows = [{'h': 1}, {'h': 1}, {'h': 2}, {'h': 3}, {'h': 3}, {'h': 3}]
            (base / 'records' / 'census.json').write_text(json.dumps({'1901': rows}), encoding='utf-8')
            out = ev.census_events(base, 'Alpha', {})
        self.assertEqual(out[0]['household_sizes'], [2, 1, 3])
        self.assertIn('6 people in 3 households', out[0]['text'])


class RegisterFamilyTests(unittest.TestCase):
    """A surname known only from the parish register is a family too, so no baptism is left on its own."""

    def bap(self, n, father, iso, mother='Mary Kelly'):
        y, m, d = iso.split('-')
        return {'id': f'alpha:baptism:B{n}', 'type': 'baptism', 'milestone': False,
                'date': {'kind': 'exact', 'label': f'{int(d)} March {y}', 'iso': iso}, 'sort': iso,
                'title': 'Baptism of Anne ' + father.split()[-1], 'text': f'Father: {father}.', 'media': [],
                'people': [{'name': 'Anne ' + father.split()[-1], 'role': 'child baptised'},
                           {'name': father, 'role': 'father'}, {'name': mother, 'role': 'mother'}],
                'association': {'basis': 'page_place', 'label': ''},
                'source': {'label': 'Register', 'url': '', 'reference': f'B{n}'}}

    def story(self, census_rows, baps):
        found = AutoFamilyTests().families(census_rows)
        events = [census(1901, 61, 14), census(1911, 62, 10)] + baps
        fam = {'names': {'families': len(found)}, 'threads': found, 'highlights': [found[0]['id']], 'register': None}
        doc, _ = bd.generate('Alpha', 'alpha', PLACE, events, today=TODAY, fam=fam)
        return [x for c in doc['chapters'] for x in c['beats']]

    def head(self, sur):
        return AutoFamilyTests().head(sur, 'John', 1)

    def test_a_surname_only_in_the_register_becomes_a_family_with_its_baptism(self):
        beats = self.story({'1901': [self.head('Boyle')], '1911': [self.head('Boyle')]},
                           [self.bap(1, 'Francis Harraghy', '1875-03-31')])
        bap = next(b for b in beats if b['kind'] == 'baptism')
        self.assertEqual(bap['thread']['label'], 'Harraghy')
        head = next(b for b in beats if b['kind'] == 'familyhead' and b['thread']['label'] == 'Harraghy')
        self.assertIn('in 1875', head['caption'])
        self.assertLess(beats.index(head), beats.index(bap))

    def test_a_baptism_before_the_census_widens_where_its_family_appears(self):
        beats = self.story({'1901': [self.head('Boyle')], '1911': [self.head('Boyle')]},
                           [self.bap(1, 'John Boyle', '1874-02-01')])
        head = next(b for b in beats if b['kind'] == 'familyhead' and b['thread']['label'] == 'Boyle')
        self.assertIn('from 1874 to 1911', head['caption'])
        bap = next(b for b in beats if b['kind'] == 'baptism')
        self.assertLess(beats.index(head), beats.index(bap))

    def test_no_baptism_is_left_in_the_townland_section(self):
        beats = self.story({'1901': [self.head('Boyle')], '1911': [self.head('Boyle')]},
                           [self.bap(1, 'John Boyle', '1874-02-01'), self.bap(2, 'Francis Harraghy', '1875-03-31')])
        self.assertTrue(all(b.get('thread') for b in beats if b['kind'] == 'baptism'))

    def test_a_baptism_naming_only_the_mother_joins_the_mother_surname(self):
        e = self.bap(1, 'Peggy Kelly', '1873-06-15')
        e['people'] = [{'name': 'Edward', 'role': 'child baptised'}, {'name': 'Peggy Kelly', 'role': 'mother'}]
        beats = self.story({'1901': [self.head('Boyle')], '1911': [self.head('Boyle')]}, [e])
        bap = next(b for b in beats if b['kind'] == 'baptism')
        self.assertEqual(bap['thread']['label'], 'Kelly')

    def test_a_surname_known_only_in_capitals_keeps_its_mc(self):
        from tools import story_families as sf
        self.assertEqual(sf.Labels([])('MCGINTY'), 'McGinty')
        self.assertEqual(sf.Labels([])('GILDEA'), 'Gildea')


class HedgeCheckTests(unittest.TestCase):
    def test_a_surname_is_not_a_hedge(self):
        self.assertFalse(bd.hedge_in('The Likelys and the Likely family lived here.', 'likely'))
        self.assertFalse(bd.hedge_in('Mary Likely was 40.', 'likely'))

    def test_a_hedge_is_still_caught_in_the_middle_or_the_start_of_a_sentence(self):
        self.assertTrue(bd.hedge_in('They were probably cousins.', 'probably'))
        self.assertTrue(bd.hedge_in('It is likely they were cousins.', 'likely'))
        self.assertTrue(bd.hedge_in('Two families lived here. Perhaps they were cousins.', 'perhaps'))


class RegisterCoverTests(unittest.TestCase):
    """The parish register cover is one shared image on every register beat, with the NLI credit."""

    def test_register_beat_carries_the_shared_cover(self):
        ev = {'id': 'x:register:tawnawilly', 'type': 'register', 'baptisms': 2, 'marriages': 0, 'marriages_placed': False,
              'date': {'kind': 'range', 'label': '1874 to 1875', 'iso': '1874'}, 'sort': '1874-01-01',
              'association': {'basis': 'page_place', 'label': ''}}
        b = bd.register_beat(ev, {'townland': 'x', 'name': 'X', 'logainm_id': '', 'lat': None, 'lon': None})
        self.assertEqual(b['media'], [bd.COVER_FILE])

    def test_cover_files_and_credit_exist(self):
        root = bd.ROOT
        self.assertTrue((root / 'docs' / 'media' / bd.COVER_FILE).is_file())
        self.assertEqual(bd.COVER_MEDIA['url'], 'media/' + bd.COVER_FILE)
        self.assertFalse((root / 'shared_media').exists())
        self.assertFalse((root / 'docs' / 'shared').exists())
        self.assertIn(bd.COVER_MEDIA['credit'], bd.credits.CREDITS)
        import csv, hashlib
        rows = list(csv.DictReader((root / 'data/source/nli_parish/tawnawilly/images/manifest.csv').open(encoding='utf-8')))
        for r in rows:
            data = (root / 'data/source/nli_parish/tawnawilly/images' / r['file']).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), r['sha256'])


class SceneStageTests(unittest.TestCase):
    """The scene stage is map only. The walk and timeline stages were retired with those pages."""

    def problems(self, stage):
        b = {'id': 'x:beat:title:x', 'kind': 'title', 'chapter': 'x:ch:title',
             'time': {'label': '1901', 'iso': '1901', 'sort': '1901-01-01', 'approximate': False},
             'place': {'townland': 'x', 'camera': 'parish'}, 'scene': {'stage': stage, 'open_card': ''},
             'caption': 'Here is X.', 'evidence': {'events': [], 'basis': 'place_record', 'certainty': 'stated'},
             'duration_ms': 4000}
        return [p for p in bd.check_beat(b, {}, set()) if 'stage' in p]

    def test_map_is_accepted(self):
        self.assertEqual(self.problems('map'), [])

    def test_walk_is_rejected(self):
        self.assertEqual(self.problems('walk'), ["bad stage 'walk': the only supported stage is 'map'"])

    def test_timeline_is_rejected(self):
        self.assertEqual(self.problems('timeline'), ["bad stage 'timeline': the only supported stage is 'map'"])


class SharedPlayerTests(unittest.TestCase):
    """One player for every townland: docs/story.html is a copy of engine/story.html, each story is a data file."""

    def test_published_player_is_the_engine_player(self):
        self.assertEqual((bd.ROOT / 'docs' / 'story.html').read_bytes(), (bd.ROOT / 'engine' / 'story.html').read_bytes(),
                         'docs/story.html is stale: run python tools/build_story.py --all')

    def test_no_townland_level_story_pages(self):
        """The shared player is the only story page: no redirect or copy sits under a townland folder."""
        self.assertEqual(sorted((bd.ROOT / 'docs').glob('*/story.html')), [])

    def test_index_links_every_story_to_the_shared_player(self):
        index = (bd.ROOT / 'docs' / 'index.html').read_text(encoding='utf-8')
        slugs = [p.stem for p in (bd.ROOT / 'docs' / 'data').glob('*.js')]
        self.assertTrue(slugs)
        for slug in slugs:
            self.assertIn('href="./story.html?t=%s"' % slug, index)
        self.assertNotRegex(index, r'[a-z0-9-]+/story\.html')

    def test_writing_a_story_makes_no_townland_level_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / 'engine').mkdir()
            (root / 'docs').mkdir()
            (root / 'engine' / 'story.html').write_bytes((bd.ROOT / 'engine' / 'story.html').read_bytes())
            with mock.patch.object(bd, 'ROOT', root):
                dest = bd.write_page('x', {'townland': 'X', 'slug': 'x', 'chapters': []}, {'rows': [], 'base_url': 'x/'})
            self.assertEqual(dest, root / 'docs' / 'data' / 'x.js')
            self.assertTrue((root / 'docs' / 'story.html').is_file())
            self.assertEqual(list((root / 'docs').glob('*/story.html')), [])

    def test_data_file_is_data_only(self):
        text = (bd.ROOT / 'docs' / 'data' / 'druminnin.js').read_text(encoding='utf-8')
        self.assertTrue(text.startswith('window.STORY_DATA={'))
        self.assertNotIn('<style', text)

    def test_inline_page_still_works_for_previews(self):
        page = bd.render_page({'townland': 'X', 'slug': 'x', 'chapters': []}, {'rows': []})
        self.assertIn('window.STORY_DATA=', page)


def head_row(sur, first, house, role='Head'):
    return {'h': house, 's': sur, 'f': first, 'a': 40, 'x': 'M', 'r': role, 'm': '', 'o': '', 'i': 0, 'ref': 'r'}


class AuthoredCoverageTests(unittest.TestCase):
    """covers_census_years: only a declaration lets an authored family caption replace a census beat."""

    CENSUS = {'1901': [head_row('Zzalpha', 'John', 1), head_row('Zzbeta', 'Ann', 2)],
              '1911': [head_row('Zzalpha', 'John', 1)]}
    CAPTION = 'The Zzalphas were there in 1901 and 1911.'

    def threads(self, covers=None, families='Zzalpha'):
        from tools import events as bt, story_families as sf
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / 'alpha'
            (base / 'records').mkdir(parents=True)
            (base / 'records' / 'census.json').write_text(json.dumps(self.CENSUS), encoding='utf-8')
            head, row = 'families,sort,caption', f'{families},1855-07-02,{self.CAPTION}'
            if covers is not None:
                head, row = head + ',covers_census_years', row + ',' + covers
            (Path(tmp) / 'alpha_family_beats.csv').write_text(head + '\n' + row + '\n', encoding='utf-8')
            with mock.patch.object(bt, 'ASSOC_DIR', Path(tmp)):
                return sf.threads(base, 'alpha')

    def years(self, **kw):
        return [e['date']['label'] for e in self.threads(**kw)[0]['events']]

    def test_a_year_in_the_caption_declares_nothing(self):
        self.assertEqual(self.years(), ['1901', '1911'])        # no column at all
        self.assertEqual(self.years(covers=''), ['1901', '1911'])

    def test_a_declared_year_replaces_that_beat_only(self):
        self.assertEqual(self.years(covers='1901'), ['1911'])
        self.assertEqual(self.years(covers='1901;1911'), [])

    def test_invalid_and_duplicate_years_fail(self):
        for bad in ('1891', 'soon', '1901;1901', '1901;'):
            with self.assertRaisesRegex(ValueError, 'row 1: covers_census_years'):
                self.threads(covers=bad)

    def test_a_year_without_family_evidence_fails(self):
        with self.assertRaisesRegex(ValueError, 'no 1926 census evidence for the Zzalpha family'):
            self.threads(covers='1926')

    def test_every_family_in_the_row_needs_evidence(self):
        self.assertEqual(self.years(covers='1901', families='Zzalpha;Zzbeta'), ['1911'])
        with self.assertRaisesRegex(ValueError, 'no 1911 census evidence for the Zzbeta family'):
            self.threads(covers='1911', families='Zzalpha;Zzbeta')

    def test_a_surname_with_no_authored_row_is_still_told_by_the_records(self):
        from tools import events as bt, story_families as sf
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / 'alpha'
            (base / 'records').mkdir(parents=True)
            (base / 'records' / 'census.json').write_text(json.dumps(self.CENSUS), encoding='utf-8')
            (Path(tmp) / 'alpha_family_beats.csv').write_text(
                f'families,sort,caption\nZzalpha,1855-07-02,{self.CAPTION}\n', encoding='utf-8')
            with mock.patch.object(bt, 'ASSOC_DIR', Path(tmp)):
                found = sf.threads(base, 'alpha')
        self.assertEqual([t['label'] for t in found if not t.get('auto')], ['Zzalpha'])
        self.assertEqual([t['label'] for t in found if t.get('auto')], ['Zzbeta'])
        self.assertEqual(found[1]['id'], 'alpha:family:02')       # numbered after the rows of the family beats file


class CensusClaimTests(unittest.TestCase):
    def family(self, caption, groups=(('Kelly', ['Hugh']),), houses=None):
        from tools import story_claims as sc
        ev = {'id': 'x:familycensus:01:1901', 'type': 'family_census', 'date': {'label': '1901'},
              'groups': list(groups), 'households': houses if houses is not None else [[head_row('Kelly', 'Hugh', 1)]]}
        return sc.claim_problems({'kind': 'familycensus', 'caption': caption, 'evidence': {'events': [ev['id']]}},
                                 {ev['id']: ev})

    def general(self, caption):
        from tools import story_claims as sc
        ev = census(1901, 93, 18)
        return sc.claim_problems({'kind': 'census', 'caption': caption, 'evidence': {'events': [ev['id']]}},
                                 {ev['id']: ev})

    def test_a_people_count_is_not_a_household_count(self):
        self.assertTrue(self.general('In 1901, eighteen people lived there.'))
        self.assertTrue(self.general('In 1901 there were 93 households.'))
        self.assertTrue(self.family('X had one Kelly household in 1901, with one boarder.'))
        self.assertTrue(self.family('X had four Kelly households in 1901.'))

    def test_general_totals_pass_after_a_year(self):
        self.assertEqual(self.general('In 1901, 93 people in eighteen households lived there.'), [])

    def test_a_boarder_is_not_a_household_head(self):
        found = self.family('X had one Kelly household in 1901.', houses=[[head_row('Kelly', 'Hugh', 1, 'Boarder')]])
        self.assertTrue(any('not returned as head' in p for p in found))

    def test_family_household_counts_match_the_groups(self):
        self.assertEqual(self.family('X had one Kelly household in 1901, headed by Hugh.'), [])

    def test_a_forename_with_a_full_stop_is_read_whole(self):
        groups = (('Kelly', ['Samuel A. E']),)
        self.assertEqual(self.family('X had one Kelly household in 1901, headed by Samuel A. E.', groups,
                                     [[head_row('Kelly', 'Samuel A. E', 1)]]), [])

    def test_identical_households_are_flagged_for_review(self):
        from tools import story_claims as sc
        house = [head_row('Kelly', 'Hugh', 1)]
        doc = {'chapters': [{'beats': [{'id': 'x:beat', 'kind': 'familycensus', 'caption': 'X.',
                                        'evidence': {'events': ['e']}}]}]}
        self.assertIn('identical members', sc.review_flags(doc, [], {'e': {'households': [house, house]}})[0])

    def threads(self, rows):
        from tools import story_families as sf
        return AutoFamilyTests().families({'1901': rows})

    def test_two_head_rows_make_one_household_and_name_nobody(self):
        t = self.threads([head_row('Zzalpha', 'Hugh', 1), head_row('Zzalpha', 'Ann', 1)])[0]
        ev = t['events'][0]
        self.assertEqual((t['households'], ev['text'], ev['unclear_heads']), (1, '1 Zzalpha household.', 1))
        b = bd.family_census_beat(ev, {'townland': 'x', 'name': 'X', 'logainm_id': 1, 'lat': 54.0, 'lon': -8.0},
                                  dict(t, key='k'))
        self.assertEqual(b['caption'], 'X had one Zzalpha household in 1901.')

    def test_two_forms_at_one_house_number_are_two_households(self):
        rows = [head_row('Zzalpha', 'Hugh', 1), dict(head_row('Zzalpha', 'Ann', 1), ref='s')]
        ev = self.threads(rows)[0]['events'][0]
        self.assertEqual(ev['text'], '2 Zzalpha households, headed by Hugh and Ann.')
        self.assertEqual([len(h) for h in ev['households']], [1, 1])

    def test_a_form_without_a_head_stays_with_its_house(self):
        from tools import story_families as sf
        rows = [dict(head_row('Zzalpha', 'Philip', 1, 'Son'), ref='s'), head_row('Zzalpha', 'Pat', 1)]
        self.assertEqual([len(h) for h in sf.households(rows)], [2])

    def test_unclear_heads_are_flagged_for_review(self):
        from tools import story_claims as sc
        doc = {'chapters': [{'beats': [{'id': 'x:beat', 'kind': 'familycensus', 'caption': 'X.',
                                        'evidence': {'events': ['e']}}]}]}
        self.assertIn('no head named', sc.review_flags(doc, [], {'e': {'unclear_heads': 1}})[0])


class ValuationClaimTests(unittest.TestCase):
    def check(self, held, caption):
        from tools import story_claims as sc
        ev = {'id': 'v', 'type': 'valuation', 'text': f'Valued. 25 {held}.'}
        return sc.claim_problems({'kind': 'valuation', 'caption': caption, 'evidence': {'events': ['v']}}, {'v': ev})

    def test_index_entries_are_not_printed_page_plots(self):
        self.assertEqual(self.check('occupiers are named for the townland', 'Here, 25 occupiers are named.'), [])
        self.assertTrue(self.check('occupiers are named for the townland', 'Here, 25 plots are numbered.'))

    def test_plots_are_not_occupiers(self):
        self.assertEqual(self.check('plots are numbered for the townland', 'Here, 25 plots are numbered.'), [])
        self.assertTrue(self.check('plots are numbered for the townland', 'Here, 25 occupiers are named.'))


class CaptionQualityTests(unittest.TestCase):
    def doc(self, caption):
        return {'chapters': [{'beats': [{'id': 'x:beat:1', 'caption': caption}]}]}

    def test_a_short_caption_has_no_warning(self):
        from tools import caption_quality as cq
        self.assertEqual(cq.warnings(self.doc('Hugh Kelly farmed here. His son followed him.')), [])

    def test_a_long_caption_is_warned_with_its_counts(self):
        from tools import caption_quality as cq
        found = cq.warnings(self.doc('word ' * 46 + 'end.'))
        self.assertIn('x:beat:1: 47 words, 1 sentences', found[0])

    def test_sentences_are_counted(self):
        from tools import caption_quality as cq
        self.assertEqual(cq.measure('One here. Two here! Three at St. Patrick? J. Kelly four.')['sentences'], 4)

    def test_a_warning_does_not_fail_a_build(self):
        long = family(1, ' '.join(['Kelly'] * 60) + '.')
        doc, _ = bd.generate('Cullionboy', 'cullionboy', PLACE, FULL + [long], today=TODAY, fam=told('Gildea'))
        from tools import caption_quality as cq
        self.assertTrue(cq.warnings(doc))


class PhotographDateTests(unittest.TestCase):
    ROW = {'file': 'k.jpg', 'caption': 'Visitors', 'date': '1930'}

    def test_an_exact_year_is_placed(self):
        self.assertEqual(len(bd.dated_photo_beats([self.ROW], PLACE_BEAT)), 1)

    def test_an_approximate_date_is_not_placed(self):
        for date in ('c. 1930s', '1930s', 'c. 1930', ''):
            self.assertEqual(bd.dated_photo_beats([dict(self.ROW, date=date)], PLACE_BEAT), [])


PLACE_BEAT = {'townland': 'x', 'name': 'X', 'logainm_id': 1, 'lat': 54.0, 'lon': -8.0}


if __name__ == '__main__':
    unittest.main()


class RegisterStoryRuleTests(unittest.TestCase):
    def test_one_register_event_is_enough_for_a_story(self):
        self.assertTrue(bd.enough_for_story([{'type': 'baptism'}]))
        self.assertTrue(bd.enough_for_story([{'type': 'marriage'}]))
        self.assertFalse(bd.enough_for_story([{'type': 'census'}]))
        self.assertTrue(bd.enough_for_story([{'type': 'civil'}]))
        self.assertTrue(bd.enough_for_story([{'type': 'census'}, {'type': 'valuation'}]))

    def test_civil_records_alone_give_the_story_its_years(self):
        self.assertEqual(bd.widen_span('', '', [1870, 1902]), ('1870', '1902'))
        self.assertEqual(bd.widen_span('', '', []), ('', ''))

    def test_unclear_details_are_named_in_plain_words(self):
        self.assertEqual(bd.unclear_sentence({'unclear': ['date']}), 'The page is unclear on the date.')
        self.assertEqual(bd.unclear_sentence({'unclear': ['date', "mother's name"]}, 'For Eleanora, '),
                         "For Eleanora, the page is unclear on the date and mother's name.")
        self.assertEqual(bd.unclear_sentence({}), '')


class RegisterEntryImageTests(unittest.TestCase):
    """A parish marriage with a crop in the library is shown as transcription and image, like a civil record."""
    EVENT = {'register': 'tawnawilly', 'source': {'label': 'Register, page 37', 'reference': 'TAW-M-p037-r1'},
             'recorded': '9 Jan 1873 | A Griffith x B Cassidy | W: C Meehan; D Meehan | P. Kelly'}

    def test_the_entry_is_transcribed_beside_its_image(self):
        panel = bd.register_transcript(self.EVENT)
        self.assertEqual([(r['ref'], r['name']) for r in panel['rows']],
                         [('Married', '9 Jan 1873'), ('Groom', 'A Griffith'), ('Bride', 'B Cassidy'),
                          ('Witness', 'C Meehan'), ('Witness', 'D Meehan'), ('Priest', 'P. Kelly')])
        self.assertEqual(panel['images'][0]['file'], 'sources/tawnawilly-register/marriage-taw-m-p037-r1.jpg')
        self.assertIn('NLI Licence', panel['images'][0]['credit'])

    def test_no_panel_without_an_image(self):
        event = dict(self.EVENT, source={'label': 'Register', 'reference': 'TAW-M-p999-r1'})
        self.assertIsNone(bd.register_transcript(event))


class RegisterBaptismImageTests(unittest.TestCase):
    """A parish baptism with an image is transcribed beside it; several in one year are listed, each opening its own."""
    PLACE = {'townland': 'x', 'name': 'Rossilly', 'logainm_id': '', 'lat': None, 'lon': None}

    def event(self, ref, child):
        return {'id': f'rossilly:baptism:{ref}', 'type': 'baptism', 'register': 'tawnawilly', 'sort': '1875-07-10',
                'title': f'Baptism of {child}', 'date': {'label': '10 Jul 1875', 'iso': '1875-07-10'},
                'people': [], 'association': {'basis': 'page_place'},
                'source': {'label': 'Register, page 9', 'reference': ref},
                'recorded': f'10 Jul 1875 | {child} | F: A Meehan | M: B Cassidy | Rossilly | S: C Gallagher; D Doherty | P.K.'}

    def test_one_baptism_shows_its_entry(self):
        [b] = bd.baptism_beats([self.event('TAW-B-p004-r1', 'Ann')], self.PLACE, media=('cover.jpg',))
        self.assertEqual([r['ref'] for r in b['transcript']['rows']],
                         ['Baptised', 'Child', 'Father', 'Mother', 'Townland', 'Sponsor', 'Sponsor', 'Priest'])
        self.assertEqual(b['transcript']['images'][0]['file'], 'sources/tawnawilly-register/baptism-taw-b-p004-r1.jpg')
        self.assertEqual(b['media'], [])

    def test_several_in_a_year_are_listed_and_each_opens_its_own(self):
        [b] = bd.baptism_beats([self.event('TAW-B-p004-r1', 'Ann'), self.event('TAW-B-p004-r2', 'John')], self.PLACE)
        self.assertEqual([(r['ref'], r['name']) for r in b['transcript']['rows']], [('10 Jul', 'Ann'), ('10 Jul', 'John')])
        self.assertIn('p004-r2', b['transcript']['rows'][1]['record']['images'][0]['file'])


class MarriageBeatTests(unittest.TestCase):
    PLACE = {'townland': 'x', 'name': 'Rossilly', 'logainm_id': '', 'lat': None, 'lon': None}

    def event(self, via, doubt=False, unclear=()):
        e = {'id': 'rossilly:marriage:DRH-M-p006-r1', 'type': 'marriage', 'sort': '1873-01-02', 'title': 'Marriage',
             'text': '', 'media': [], 'via': via, 'whose': 'groom', 'date': {'kind': 'exact', 'label': '2 January 1873', 'iso': '1873-01-02'},
             'people': [{'name': 'Joannes Connolly', 'role': 'groom'}, {'name': 'Isabella Kelly', 'role': 'bride'}],
             'association': {'basis': 'page_place_doubtful' if doubt else 'page_place', 'label': ''},
             'source': {'label': 's', 'url': '', 'reference': 'DRH-M-p006-r1'}}
        if unclear:
            e['unclear'] = list(unclear)
        return e

    def caption(self, **kw):
        return bd.marriage_beats([self.event(**kw)], self.PLACE)[0]['caption']

    def test_who_lived_at_the_townland(self):
        self.assertIn('Both lived at Rossilly.', self.caption(via=['groom', 'bride']))
        self.assertIn('He lived at Rossilly.', self.caption(via=['groom', 'groom_parents']))
        self.assertIn('She lived at Rossilly.', self.caption(via=['bride']))
        self.assertIn("The bride's parents lived at Rossilly.", self.caption(via=['bride_parents']))
        self.assertIn('Both sets of parents lived at Rossilly.', self.caption(via=['groom_parents', 'bride_parents']))

    def test_a_doubtful_place_is_told_with_possibly(self):
        b = bd.marriage_beats([self.event(via=['groom'], doubt=True)], self.PLACE)[0]
        self.assertIn('He possibly lived at Rossilly.', b['caption'])
        self.assertEqual(b['evidence']['certainty'], 'possible')

    def test_unclear_details_are_named_and_the_date_is_told(self):
        cap = self.caption(via=['groom'], unclear=["bride's name"])
        self.assertTrue(cap.startswith('Joannes Connolly and Isabella Kelly were married on 2 January 1873.'))
        self.assertTrue(cap.endswith("The page is unclear on the bride's name."))


class BlankAndPlaceholderSurnamesAreNotFamilies(unittest.TestCase):
    """A blank surname (a Sister returned by her name in religion) and the estate placeholder 'unresolved' are
    not families: they are not counted in the title and not listed in a milestone caption."""

    def test_named(self):
        from tools import story_families as sf
        self.assertFalse(sf._named(''))
        self.assertFalse(sf._named('  '))
        self.assertFalse(sf._named('unresolved'))
        self.assertFalse(sf._named('Unresolved'))
        self.assertTrue(sf._named('Gildea'))

    def test_blank_and_unresolved_surnames_are_not_counted(self):
        import csv
        from tools import events as bt, story_families as sf
        cols = ['source_date', 'source', 'holding_id', 'forename_as_written', 'surname_as_written',
                'yearly_rent', 'notes', 'interpreted_surname']
        rows = [('1825', 'Map', '1', 'A', 'Zzalpha', '', '', 'Zzalpha'),
                ('1825', 'Map', '2', 'B', 'x', '', '', 'unresolved'),
                ('1825', 'Map', '3', 'C', 'x', '', '', '')]
        with tempfile.TemporaryDirectory() as tmp:
            with open(Path(tmp) / 'alpha_holdings_observations.csv', 'w', encoding='utf-8', newline='') as fh:
                w = csv.writer(fh)
                w.writerow(cols)
                w.writerows(rows)
            base = Path(tmp) / 'alpha'
            (base / 'records').mkdir(parents=True)
            head = lambda sur: {'h': 1, 's': sur, 'f': 'X', 'a': 40, 'x': 'M', 'r': 'Head', 'm': '', 'o': '', 'i': 0, 'ref': 'r'}
            (base / 'records' / 'census.json').write_text(json.dumps({'1901': [head('Zzbeta'), head('')]}), encoding='utf-8')
            with mock.patch.object(bt, 'ESTATE_DIR', Path(tmp)):
                self.assertEqual(sf.names(base)['families'], 2)     # Zzalpha and Zzbeta only
