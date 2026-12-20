"""Tests for tools/unplaced_report.py, the one report of what no source could place."""
import csv
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools import unplaced_report as ur


def write(path, header, rows):
    with open(path, 'w', encoding='utf-8', newline='') as h:
        w = csv.writer(h)
        w.writerow(header)
        w.writerows(rows)


class Report(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        t = self.tmp
        write(t / 'census.csv', ['ded', 'census_year', 'census_spelling', 'rows', 'status', 'accepted_logainm_id',
                                 'similar_places_not_confirmed', 'reviewer_note'],
              [['Donegal', '1901', 'Lisnapask', '12', 'unreviewed', '', 'Lisnapaste', ''],
               ['Donegal', '1901', 'Aghadoey', '3', 'accepted', '1', '', ''],
               ['Donegal', '1911', 'Tully', '4', 'ambiguous', '', '', '']])
        write(t / 'civil.csv', ['place_as_written', 'place_status', 'count', 'rows', 'suggestion'],
              [['Ardnagallagh', 'unmatched', '1', 'CIV-M-1', 'Ardnagalliagh'], ['Auchlin', 'alias', '1', 'CIV-M-2', '']])
        write(t / 'taw.csv', ['row_id', 'townland_as_written', 'townland_status', 'logainm_id'],
              [['B1', '', '', ''], ['B2', '', '', ''], ['B3', 'Finmore', 'unmapped', ''],
               ['B4', 'Drumenny', 'ambiguous', ''], ['B5', 'Skreen', 'verified', '14000']])
        self.patches = [mock.patch.object(ur, 'CENSUS_REVIEW', t / 'census.csv'),
                        mock.patch.object(ur, 'CIVIL_REVIEW', t / 'civil.csv'),
                        mock.patch.object(ur, 'TAW_BAPTISMS', t / 'taw.csv'),
                        mock.patch.object(ur, 'DRH_RAW', t / 'none')]
        for p in self.patches:
            p.start()
            self.addCleanup(p.stop)

    def test_census_lists_only_what_is_not_matched_or_decided(self):
        rows = ur.census_rows()
        self.assertEqual([(r['source'], r['place_as_written'], r['count']) for r in rows],
                         [('census 1901', 'Lisnapask', 12), ('census 1911', 'Tully', 4)])
        self.assertEqual(rows[0]['suggestion'], 'Lisnapaste')
        self.assertIn('more than one townland', rows[1]['reason'])

    def test_civil_lists_unmatched_and_ambiguous_only(self):
        rows = ur.civil_rows()
        self.assertEqual([r['place_as_written'] for r in rows], ['Ardnagallagh'])
        self.assertEqual(rows[0]['suggestion'], 'Ardnagalliagh')

    def test_register_groups_by_written_place_and_keeps_the_blank(self):
        rows = {r['place_as_written']: r for r in ur.tawnawilly_rows()}
        self.assertEqual(rows['(no place recorded)']['count'], 2)
        self.assertEqual(rows['(no place recorded)']['decide_in'], '')
        self.assertEqual(rows['Finmore']['count'], 1)
        self.assertIn('more than one townland', rows['Drumenny']['reason'])
        self.assertNotIn('Skreen', rows)

    def test_every_row_has_the_columns_and_the_report_is_written(self):
        out = self.tmp / 'out.csv'
        rows = ur.main(['--out', str(out)])
        with out.open(encoding='utf-8', newline='') as h:
            written = list(csv.DictReader(h))
        self.assertEqual(len(written), len(rows))
        self.assertEqual(list(written[0].keys()), ur.FIELDS)

    def test_examples_are_cut_at_five(self):
        r = ur.row('s', 'x', 'p', 7, 'why', examples=[f'R{i}' for i in range(7)])
        self.assertTrue(r['example_rows'].endswith('(and 2 more)'))


class DrumhomeResidences(unittest.TestCase):
    """The Drumhome rows list every residence the parish check does not place. The files and the check are made up."""

    def test_only_residences_the_parish_check_does_not_place_are_listed(self):
        with tempfile.TemporaryDirectory() as d:
            raw = Path(d)
            write(raw / 'drumhome_baptisms_raw.csv', ['row_id', 'reading_1'],
                  [['B1', 'a | b | c | d | e | Zzplaced'], ['B2', 'a | b | c | d | e | Zzmissing'],
                   ['B3', 'a | b | c | d | e | Zzmissing']])
            write(raw / 'drumhome_marriages_raw.csv', ['row_id', 'reading_1'],
                  [['M1', 'R: Zzambiguous'], ['M2', 'R: Zzexternal']])
            verdicts = {'Zzplaced': ('in_parish', '', 1.0), 'Zzexternal': ('external', '', 1.0),
                        'Zzmissing': ('unmatched', 'Zzmissin', 0.9), 'Zzambiguous': ('ambiguous', '', 0.5)}
            with mock.patch.object(ur, 'DRH_RAW', raw), mock.patch.object(ur.rpc, 'load', return_value={}), \
                    mock.patch.object(ur.rpc, 'classify', side_effect=lambda value, ctx: verdicts[value]):
                rows = ur.drumhome_rows()
        self.assertEqual({r['place_as_written']: r['count'] for r in rows}, {'Zzmissing': 2, 'Zzambiguous': 1})
        self.assertTrue(all(r['source'].startswith('Drumhome') for r in rows))
        self.assertNotIn('in_parish', {r['reason'] for r in rows})


if __name__ == '__main__':
    unittest.main()
