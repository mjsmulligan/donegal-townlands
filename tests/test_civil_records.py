"""Tests for tools/civil_records.py, the integrity check on the civil records source files.
Every test but the last works in a temporary directory; the last checks the real files."""
import csv
import datetime
import tempfile
import unittest
from pathlib import Path

from tools import civil_records as cr

TODAY = datetime.date(2026, 11, 29)


def blank(name):
    return dict.fromkeys(cr.COLUMNS[name], '')


def marriage(**kw):
    r = blank('marriages')
    r.update(row_id='CIV-M-mountcharles-1878-006', record_type='marriage', image_id='06058320', entry_no='6',
             provenance='image_read', batch_id='B-2026-11-28-01', date_married='16th February 1878')
    r.update(kw)
    return r


def birth(**kw):
    r = blank('births')
    r.update(row_id='CIV-B-prov-001', record_type='birth', provenance='study_note', batch_id='B-2026-11-28-01',
             date_born='20 Sept 1879')
    r.update(kw)
    return r


def death(**kw):
    r = blank('deaths')
    r.update(row_id='CIV-D-laghey-1930-324', record_type='death', entry_no='324', image_id='04332987',
             provenance='image_checked', batch_id='B-2026-11-28-01', date_died='June 1930')
    r.update(kw)
    return r


def batch(**kw):
    b = dict(batch_id='B-2026-11-28-01', date='2026-11-28', added_by='assistant', method='image_read',
             search_scope='x', rows_added='3', files='births.csv,deaths.csv,marriages.csv', note='')
    b.update(kw)
    return b


class CivilRecordsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def write(self, name, rows, columns=None):
        columns = columns or (cr.BATCH_COLUMNS if name == 'batches' else cr.COLUMNS[name])
        with (self.dir / (name + '.csv')).open('w', encoding='utf-8', newline='') as h:
            w = csv.DictWriter(h, columns, lineterminator='\n')
            w.writeheader()
            w.writerows(rows)

    def good(self, births=None, marriages=None, deaths=None, batches=None):
        self.write('births', [birth()] if births is None else births)
        self.write('marriages', [marriage()] if marriages is None else marriages)
        self.write('deaths', [death()] if deaths is None else deaths)
        self.write('batches', [batch()] if batches is None else batches)

    def problems(self):
        return cr.check(self.dir, TODAY)

    def has(self, text):
        found = [p for p in self.problems() if text in p]
        self.assertTrue(found, f'no problem mentioning {text!r} in {self.problems()}')

    def test_good_files_pass_and_an_absent_folder_is_empty(self):
        self.good()
        self.assertEqual(self.problems(), [])
        self.assertEqual(cr.check(self.dir / 'none', TODAY), [])

    def test_a_row_id_repeating_within_or_across_files_is_refused(self):
        self.good(marriages=[marriage(), marriage()], batches=[batch(rows_added='4')])
        self.has('row_id repeats')

    def test_the_same_key_in_another_file_cannot_hide_because_the_letter_must_match(self):
        self.good(births=[birth(row_id='CIV-M-prov-001')], batches=[batch()])
        self.has('letter in the row_id')

    def test_a_malformed_row_id_is_refused(self):
        self.good(births=[birth(row_id='CIV-B-Donegal-1879-9')])
        self.has('row_id must be')

    def test_an_entry_number_must_agree_with_the_row_id_and_a_provisional_row_has_none(self):
        self.good(marriages=[marriage(entry_no='7')])
        self.has('does not agree')
        self.good(births=[birth(entry_no='3')])
        self.has('provisional row has no entry number')

    def test_unknown_provenance_and_a_missing_image_id_are_refused(self):
        self.good(births=[birth(provenance='guess')])
        self.has('provenance')
        self.good(marriages=[marriage(image_id='')])
        self.has('needs an image_id')

    def test_a_study_note_needs_no_image_id(self):
        self.good()
        self.assertEqual(self.problems(), [])

    def test_an_unknown_batch_is_refused(self):
        self.good(births=[birth(batch_id='B-2026-01-01-01')])
        self.has('not in batches.csv')

    def test_a_batch_must_count_its_rows_and_name_its_files(self):
        self.good(batches=[batch(rows_added='5')])
        self.has('says 5 rows')
        self.good(batches=[batch(files='births.csv')])
        self.has('lists files')

    def test_batch_ids_and_methods_are_checked(self):
        self.good(batches=[batch(batch_id='B-26-1'), ])
        self.has('must look like')
        self.good(batches=[batch(), batch(rows_added='0')])
        self.has('repeats')
        self.good(batches=[batch(method='memory')])
        self.has('method')

    def test_columns_must_match_the_schema_in_order(self):
        self.good()
        self.write('births', [], columns=list(reversed(cr.COLUMNS['births'])))
        self.has('columns do not match')

    def test_previous_ids_are_never_reused(self):
        self.good(marriages=[marriage(previous_row_id='CIV-M-prov-001', row_id='CIV-M-mountcharles-1878-006')],
                  births=[birth(row_id='CIV-B-prov-001')])
        self.assertEqual(self.problems(), [])
        self.good(marriages=[marriage(previous_row_id='CIV-M-mountcharles-1878-006')])
        self.has('also a current row_id')
        self.good(marriages=[marriage(previous_row_id='CIV-M-prov-001'),
                             marriage(row_id='CIV-M-mountcharles-1878-007', entry_no='7', previous_row_id='CIV-M-prov-001')],
                  batches=[batch(rows_added='4')])
        self.has('already used')

    def test_the_privacy_rule_is_applied(self):
        self.good(births=[birth(date_born='4 May 1930')])
        self.has('less than 100 years')
        self.good(marriages=[marriage(date_married='10 June 1960')])
        self.has('less than 75 years')
        self.good(deaths=[death(date_died='3 March 1990')])
        self.has('less than 50 years')
        self.good(deaths=[death(date_died='1 January 1976')])
        self.assertEqual(self.problems(), [])

    def test_a_source_url_must_be_a_web_address(self):
        self.good(marriages=[marriage(source_url='C:/images/x.png')])
        self.has('web address')

    def test_year_in_reads_the_year_as_written(self):
        self.assertEqual(cr.year_in('16th February 1878'), 1878)
        self.assertEqual(cr.year_in('1867'), 1867)
        self.assertIsNone(cr.year_in('Twenty first June'))
        self.assertIsNone(cr.year_in(''))

    def test_parse_id(self):
        self.assertEqual(cr.parse_id('CIV-M-mountcharles-1878-006'), ('M', 'mountcharles', 1878, 6))
        self.assertEqual(cr.parse_id('CIV-D-prov-012'), ('D', 'prov', None, 12))
        self.assertIsNone(cr.parse_id('CIV-X-prov-1'))

    def test_the_real_files_pass(self):
        self.assertEqual(cr.check(), [])


if __name__ == '__main__':
    unittest.main()
