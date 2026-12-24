"""The record summary shown on index cards (tools/build.py case_summary).
Every case here is a small made-up folder in a temporary directory, so no real research file is read."""
import datetime
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools import build
from tools import events as bt

TODAY = datetime.date(2026, 11, 23)
KEY = next(iter(bt.REGISTERS))


def person(n):
    return {'h': n, 's': 'Zzalpha', 'f': 'P', 'a': 30, 'r': 'Head'}


class CaseSummaryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name) / 'alpha'
        (self.base / 'records').mkdir(parents=True)

    def census(self, years):
        (self.base / 'records' / 'census.json').write_text(
            json.dumps({y: [person(i) for i in range(n)] for y, n in years.items()}), encoding='utf-8')

    def transcribed(self, n=3):
        patch = mock.patch.object(build.gv, 'occupiers', return_value=[{'occ': 'Zzalpha'}] * n)
        patch.start()
        self.addCleanup(patch.stop)

    def index_only(self, n=2):
        (self.base / 'records' / 'griffiths_index.json').write_text(
            json.dumps({'rows': [{'role': 'occupier'}] * n}), encoding='utf-8')

    def summary(self, baptisms=(), marriages=()):
        with mock.patch.object(bt, 'baptism_events', return_value=(list(baptisms), [])), \
             mock.patch.object(bt, 'marriage_events', return_value=(list(marriages), [])):
            return dict(build.case_summary(self.base, 'Alpha', TODAY))

    def test_a_studied_case_lists_every_source_it_holds(self):
        self.census({'1901': 4, '1911': 3, '1926': 2})
        self.transcribed()
        (self.base / 'media').mkdir()
        (self.base / 'media' / 'media.csv').write_text('file,scope\na.jpg,\n', encoding='utf-8')
        s = self.summary(baptisms=[{'register': KEY}])
        self.assertEqual(list(s), ['Census', "Griffith's Valuation", 'Parish register', 'Images'])
        self.assertTrue(s['Census'].startswith('1901 ('))
        self.assertIn('1911', s['Census'])
        self.assertIn('1926', s['Census'])
        self.assertIn('transcribed', s["Griffith's Valuation"])

    def test_census_counts_match_the_returns(self):
        self.census({'1901': 4, '1926': 2})
        s = self.summary()
        self.assertEqual(s['Census'], '1901 (4 people), 1926 (2)')

    def test_a_case_with_only_an_index_says_index_not_transcribed(self):
        self.index_only()
        self.assertIn('in the index', self.summary()["Griffith's Valuation"])

    def test_a_transcribed_case_does_not_say_index(self):
        self.transcribed()
        self.index_only()
        self.assertNotIn('in the index', self.summary()["Griffith's Valuation"])

    def test_baptisms_are_the_published_ones(self):
        s = self.summary(baptisms=[{'register': KEY}, {'register': KEY}])
        self.assertEqual(s['Parish register'], '2 baptisms, %s (NLI)' % bt.REGISTERS[KEY]['parish'])

    def test_a_place_record_alone_has_no_lines(self):
        (self.base / 'place.json').write_text('{"name_en": "Nowhere"}', encoding='utf-8')
        self.assertEqual(self.summary(), {})

    def test_no_em_dashes(self):
        self.census({'1901': 4, '1911': 3})
        self.transcribed()
        for k, v in self.summary(baptisms=[{'register': KEY}]).items():
            self.assertNotIn(chr(0x2014), k + v)


if __name__ == '__main__':
    unittest.main()
