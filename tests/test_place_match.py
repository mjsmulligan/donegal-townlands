"""Tests for tools/place_match.py, the one place matcher."""
import csv
import tempfile
import unittest
from pathlib import Path

from tools import place_match as pm

HELD = {'straness': [('14300', 'Straness')], 'tully': [('1', 'Tully'), ('2', 'Tully')]}
ALIASES = {'stranass': {'alias': 'Stranass', 'logainm_id': '14300', 'townland': 'Straness'}}


class Resolve(unittest.TestCase):
    def test_exact_alias_ambiguous_unmatched_and_nothing_written(self):
        r = lambda t: pm.resolve(t, HELD, ALIASES)
        self.assertEqual(r(' STRANESS '), ('14300', 'Straness', 'exact'))
        self.assertEqual(r('Stranass'), ('14300', 'Straness', 'alias'))
        self.assertEqual(r('Tully'), ('', '', 'ambiguous'))
        self.assertEqual(r('Nowhere'), ('', '', 'unmatched'))
        self.assertEqual(r(''), ('', '', ''))


class Check(unittest.TestCase):
    def test_the_real_alias_file_is_valid(self):
        self.assertEqual(pm.check(), [])

    def test_problems_are_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            places = Path(tmp) / 'places.csv'
            places.write_text('place_type,name_en,logainm_id\ntownland,Straness,14300\n', encoding='utf-8')
            path = Path(tmp) / 'a.csv'
            with path.open('w', encoding='utf-8', newline='') as h:
                w = csv.DictWriter(h, pm.FIELDS, restval='')
                w.writeheader()
                w.writerow({'alias': 'Straness', 'logainm_id': '9'})
                w.writerow({'alias': 'straness', 'logainm_id': '14300', 'authority': 'user', 'basis': 'x'})
            messages = ' '.join(pm.check(path, places))
        for words in ('not in places.csv', 'already the exact name', 'needs authority', 'needs basis', 'repeats'):
            self.assertIn(words, messages)


if __name__ == '__main__':
    unittest.main()
