"""Tests for the Drumhome normalised stage (data/source/nli_parish/drumhome/normalised/build_normalised.py)."""
import csv
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
_spec = importlib.util.spec_from_file_location(
    'drumhome_build_normalised', ROOT / 'data/source/nli_parish/drumhome/normalised/build_normalised.py')
dn = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dn)

HEAD = ['row_id', 'record_type', 'page', 'record_no', 'image_url', 'reading_1_source', 'reading_1', 'reading_2_source',
        'reading_2', 'status', 'resolved_reading', 'resolution_basis', 'resolution_by', 'resolution_date',
        'resolution_note', 'comment']


def raw(row_id, reading, status='single_reader', resolved=''):
    r = dict.fromkeys(HEAD, '')
    r.update(row_id=row_id, page='4', record_no='1', reading_1=reading, status=status, resolved_reading=resolved)
    return r


BAPTISM = ("17 Jun 1866 | Margarita Brady | B: 9 Jun 1866 | F: Joannes Brady | M: Anna Scott[?] | Ballintra "
           "| S: Joannes Carney; Maria O'Donnell | Joannes Ward Pchus")
MARRIAGE = ("12 Aug 1866 | Joannes Devenny x Catharina Gallagher | R: Cornullin; Nowhereatall[?] | Par: A; B | PR: C; D "
            "| Imp: Nullum | W: Josephus Fox; Honora Rowlan | WR: X; Y | Joannes Ward Pchus | Banns: Latin | Rem: Vidua")


class Baptisms(unittest.TestCase):
    def test_fields_are_read_and_names_stay_as_written(self):
        b = dn.build_baptism(raw('B1', BAPTISM))
        self.assertEqual((b['date_iso'], b['birth_date_iso']), ('1866-06-17', '1866-06-09'))
        self.assertEqual((b['child_forename'], b['child_surname']), ('Margarita', 'Brady'))
        self.assertEqual((b['father_forename'], b['mother_forename']), ('Joannes', 'Anna'))
        self.assertEqual((b['sponsor1'], b['sponsor2'], b['sponsor3']), ('Joannes Carney', "Maria O'Donnell", ''))
        self.assertEqual(b['baptiser'], 'Joannes Ward Pchus')

    def test_a_known_residence_gets_its_logainm_id_and_a_doubt_mark_is_remembered(self):
        b = dn.build_baptism(raw('B1', BAPTISM))
        self.assertEqual((b['townland'], b['logainm_id'], b['townland_status']), ('Ballintra', '13776', 'exact'))
        self.assertEqual(b['mother_surname'], 'Scott')
        self.assertEqual(b['doubtful_fields'], 'mother')

    def test_an_unknown_residence_is_kept_as_written(self):
        b = dn.build_baptism(raw('B1', BAPTISM.replace('Ballintra', 'Nowhereatall')))
        self.assertEqual((b['residence_as_written'], b['logainm_id'], b['townland']), ('Nowhereatall', '', ''))
        self.assertEqual(b['townland_status'], 'unmatched')

    def test_a_resolved_row_reads_its_resolved_reading(self):
        b = dn.build_baptism(raw('B1', BAPTISM, 'resolved', BAPTISM.replace('Brady', 'Braddy')))
        self.assertEqual(b['child_surname'], 'Braddy')

    def test_too_many_sponsors_fail_instead_of_being_dropped(self):
        with self.assertRaises(ValueError):
            dn.build_baptism(raw('B1', BAPTISM.replace('S: Joannes Carney;', 'S: A; B; C; D; E;')))


class Marriages(unittest.TestCase):
    def test_both_residences_are_resolved_separately(self):
        m = dn.build_marriage(raw('M1', MARRIAGE))
        self.assertEqual((m['groom_townland'], m['groom_logainm_id']), ('Cormullin', '14139'))
        self.assertEqual((m['bride_residence_as_written'], m['bride_logainm_id']), ('Nowhereatall', ''))
        self.assertEqual(m['doubtful_fields'], 'residences')

    def test_people_witnesses_and_remark_are_read(self):
        m = dn.build_marriage(raw('M1', MARRIAGE))
        self.assertEqual((m['groom_surname'], m['bride_forename']), ('Devenny', 'Catharina'))
        self.assertEqual((m['witness1'], m['witness2'], m['impediment'], m['remark']), ('Josephus Fox', 'Honora Rowlan', 'Nullum', 'Vidua'))
        self.assertEqual(m['priest'], 'Joannes Ward Pchus')


class Files(unittest.TestCase):
    def test_every_raw_row_has_one_normalised_row_and_the_committed_files_are_current(self):
        out = dn.build()
        for name, raw_name in (('drumhome_baptisms_normalised.csv', 'drumhome_baptisms_raw.csv'),
                               ('drumhome_marriages_normalised.csv', 'drumhome_marriages_raw.csv')):
            with (dn.RAW / raw_name).open(encoding='utf-8-sig', newline='') as h:
                raw_ids = [r['row_id'] for r in csv.DictReader(h)]
            norm_ids = [r['row_id'] for r in csv.DictReader(out[name].splitlines())]
            self.assertEqual(raw_ids, norm_ids)
        self.assertEqual(dn.main(['--check']), 0)

    def test_no_residence_that_the_matcher_places_is_left_unattached(self):
        for r in csv.DictReader(dn.build()['drumhome_baptisms_normalised.csv'].splitlines()):
            if r['townland_status'] in ('exact', 'alias'):
                self.assertTrue(r['logainm_id'])
            else:
                self.assertFalse(r['logainm_id'])


if __name__ == '__main__':
    unittest.main()
