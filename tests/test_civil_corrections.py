"""Checks on data/research/civil_records/mccadden_gedcom_corrections.csv: every item points at rows and people that exist."""
import csv
import glob
import json
import unittest

from tools import civil_records as cr

ROOT = cr.ROOT
FILE = ROOT / 'data' / 'research' / 'civil_records' / 'mccadden_gedcom_corrections.csv'
FIELDS = ['item', 'gedcom_person', 'gedcom_ptr', 'fact', 'gedcom_has', 'civil_says', 'civil_rows', 'kind', 'basis',
          'suggested_action', 'status', 'note']
KINDS = {'source_to_add', 'date_more_exact', 'date_differs', 'fills_gap', 'possible_addition', 'check', 'differs_hold_open'}


class CorrectionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with FILE.open(encoding='utf-8', newline='') as h:
            cls.header = next(csv.reader(h))
        with FILE.open(encoding='utf-8', newline='') as h:
            cls.rows = list(csv.DictReader(h))

    def test_columns_and_numbering(self):
        self.assertEqual(self.header, FIELDS)
        self.assertEqual([r['item'] for r in self.rows], [str(i) for i in range(1, len(self.rows) + 1)])

    def test_every_item_is_proposed_and_has_a_known_kind(self):
        for r in self.rows:
            self.assertEqual(r['status'], 'proposed', r['item'])
            self.assertIn(r['kind'], KINDS, r['item'])
            for f in ('fact', 'civil_says', 'basis', 'suggested_action'):
                self.assertTrue(r[f].strip(), f'item {r["item"]} has no {f}')

    def test_every_cited_civil_row_exists(self):
        held = {r['row_id'] for name in cr.COLUMNS for r in cr.read(cr.DIR / (name + '.csv'))[1]}
        register = {r['row_id'] for r in cr.read(ROOT / 'data/source/nli_parish/tawnawilly/normalised/tawnawilly_marriages_normalised.csv')[1]}
        for r in self.rows:
            for rid in filter(None, r['civil_rows'].split(';')):
                self.assertIn(rid, held | register, f'item {r["item"]}: {rid}')

    def test_every_cited_person_is_in_the_tree_files(self):
        ptrs = set()
        for f in glob.glob(str(ROOT / 'townlands' / '*' / 'records' / 'people.json')):
            ptrs |= {p['ptr'] for p in json.load(open(f, encoding='utf-8'))['people']}
        for r in self.rows:
            if r['gedcom_ptr']:
                self.assertIn(r['gedcom_ptr'], ptrs, f'item {r["item"]}')

    def test_a_person_with_no_pointer_is_not_given_one(self):
        for r in self.rows:
            if not r['gedcom_ptr']:
                self.assertEqual(r['gedcom_person'], '', r['item'])

    def test_the_file_names_no_one_it_may_not(self):
        text = FILE.read_text(encoding='utf-8')
        for word in ('Mulligan', 'Claude'):
            self.assertNotIn(word, text)


if __name__ == '__main__':
    unittest.main()
