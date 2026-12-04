"""tools/civil_add.py: adding civil records so a session ends with complete rows and nothing outstanding."""
import csv
import datetime
import pathlib
import shutil
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import civil_add as ca, civil_records as cr  # noqa: E402

TODAY = datetime.date(2026, 11, 30)


def birth(**kw):
    row = dict(kind='birth', registrar_district='Donegal', entry_no='79', image_id='4332987', date_registered='Eleventh February 1874',
               date_born='Sixth February 1874', place_born='Mullanalamphry', child_name='Edward', father_name='Hugh McGettigan',
               mother_name='Mary McGettigan formerly McAna')
    row.update(kw)
    return row


class AddTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name) / 'civil'
        shutil.copytree(cr.DIR, self.dir)

    def tearDown(self):
        self.tmp.cleanup()

    def plan(self, rows, method='image_checked', scope='one image', **kw):
        return ca.plan_add(rows, self.dir, method, scope, today=TODAY, **kw)

    def first_batch_today(self):
        """The batch number a new batch takes today: the files hold real batches, so it is counted, not fixed."""
        held = [b for b in cr.read(self.dir / 'batches.csv')[1] if b['batch_id'].startswith('B-2026-11-30-')]
        return f'B-2026-11-30-{len(held) + 1:02d}'

    def apply(self, plan):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(ca.stage(plan, self.dir, tmp), [])
        ca.apply_plan(plan, self.dir)

    def test_untouched_files_are_written_back_byte_for_byte(self):
        for name, columns in cr.COLUMNS.items():
            _h, rows = cr.read(self.dir / (name + '.csv'))
            out = pathlib.Path(self.tmp.name) / (name + '.csv')
            ca.write_rows(out, columns, rows)
            self.assertEqual(out.read_bytes(), (self.dir / (name + '.csv')).read_bytes(), name)

    def test_a_complete_row_gets_a_full_id_a_batch_and_passes_the_check(self):
        plan = self.plan([birth()])
        self.assertTrue(plan.ok, plan.errors)
        (name, row), = plan.new
        self.assertEqual(row['row_id'], 'CIV-B-donegal-1874-079')
        self.assertEqual((row['provenance'], row['record_type'], row['batch_id']), ('image_checked', 'birth', self.first_batch_today()))
        self.assertEqual(plan.batch['rows_added'], '1')
        self.assertEqual(plan.batch['files'], 'births.csv')
        self.apply(plan)
        self.assertEqual(cr.check(self.dir, TODAY), [])
        ids = [r['row_id'] for r in cr.read(self.dir / 'births.csv')[1]]
        self.assertIn('CIV-B-donegal-1874-079', ids)

    def test_a_second_batch_on_the_same_day_takes_the_next_number(self):
        self.apply(self.plan([birth()]))
        plan = self.plan([birth(entry_no='80', child_name='Anne', date_born='Seventh February 1874')])
        self.assertEqual(plan.batch['batch_id'], self.first_batch_today())

    def test_an_incomplete_row_is_refused_with_questions_and_nothing_is_written(self):
        before = (self.dir / 'births.csv').read_bytes()
        plan = self.plan([birth(registrar_district='', image_id='')])
        self.assertFalse(plan.ok)
        (line, _what, missing), = plan.questions
        self.assertEqual(line, 2)
        self.assertIn("the registrar's district (the page head)", missing)
        self.assertIn('the number printed on the image', missing)
        self.assertEqual((self.dir / 'births.csv').read_bytes(), before)

    def test_a_site_transcript_needs_an_address_and_no_image(self):
        plan = self.plan([birth(image_id='')], method='site_transcript')
        self.assertIn('the record page address', plan.questions[0][2])
        plan = self.plan([birth(image_id='', source_url='https://civilrecords.irishgenealogy.ie/x')], method='site_transcript')
        self.assertTrue(plan.ok, plan.questions)

    def test_a_record_is_not_added_twice(self):
        self.apply(self.plan([birth()]))
        plan = self.plan([birth()])
        self.assertFalse(plan.ok)
        self.assertIn('already held', plan.errors[0])

    def test_the_same_event_under_another_entry_is_caught_and_points_to_replaces(self):
        self.apply(self.plan([birth()]))
        plan = self.plan([birth(entry_no='99')])
        self.assertFalse(plan.ok)
        self.assertIn('replaces', plan.errors[0])

    def test_a_study_row_moves_up_keeping_its_batch_and_recording_what_differs(self):
        old = next(r for r in cr.read(self.dir / 'marriages.csv')[1] if r['row_id'] == 'CIV-M-prov-001')
        intake = dict(kind='marriage', replaces='CIV-M-prov-001', registrar_district='Mountcharles', entry_no='12', image_id='1',
                      church='RC Chapel', date_registered='1874', date_married=old['date_married'], groom_name='Somebody Else',
                      bride_name=old['bride_name'] or old['groom_name'])
        plan = self.plan([intake])
        self.assertTrue(plan.ok, plan.errors)
        (name, old_id, row, diffs), = plan.moved
        self.assertEqual((old_id, row['previous_row_id'], row['row_id']), ('CIV-M-prov-001', 'CIV-M-prov-001', 'CIV-M-mountcharles-1874-012'))
        self.assertEqual(row['batch_id'], old['batch_id'])
        self.assertEqual(plan.batch['rows_added'], '0')
        self.assertEqual(plan.batch['files'], '')
        self.assertIn('Moved up from CIV-M-prov-001', row['comment'])
        held = len(cr.read(self.dir / 'marriages.csv')[1])
        self.apply(plan)
        self.assertEqual(cr.check(self.dir, TODAY), [])
        rows = cr.read(self.dir / 'marriages.csv')[1]
        self.assertNotIn('CIV-M-prov-001', [r['row_id'] for r in rows])
        self.assertEqual(len(rows), held)

    def test_a_row_does_not_move_down(self):
        self.apply(self.plan([birth()]))
        intake = birth(entry_no='80', replaces='CIV-B-donegal-1874-079')
        plan = self.plan([intake], method='image_read')
        self.assertFalse(plan.ok)
        self.assertIn('only moves up', plan.errors[0])

    def test_a_provisional_row_is_renamed_and_the_old_id_is_kept(self):
        plan = ca.plan_rename('CIV-D-prov-001', self.dir, 'Donegal', '41', '1895', today=TODAY) if (self.dir / 'deaths.csv').read_text().count('CIV-D-prov-001') else None
        if plan is None:
            self.skipTest('no provisional death rows are loaded yet')
        self.assertTrue(plan.ok, plan.errors)
        self.assertEqual(plan.renamed, [('CIV-D-prov-001', 'CIV-D-donegal-1895-041')])

    def test_a_marriage_prov_row_is_renamed(self):
        plan = ca.plan_rename('CIV-M-prov-002', self.dir, 'Mountcharles', '7', '1874', today=TODAY)
        self.assertTrue(plan.ok, plan.errors)
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(ca.stage(plan, self.dir, tmp), [])
        ca.apply_plan(plan, self.dir)
        row = next(r for r in cr.read(self.dir / 'marriages.csv')[1] if r['row_id'] == 'CIV-M-mountcharles-1874-007')
        self.assertEqual((row['previous_row_id'], row['entry_no'], row['registrar_district']), ('CIV-M-prov-002', '7', 'Mountcharles'))
        self.assertEqual(cr.check(self.dir, TODAY), [])

    def test_a_scope_and_a_known_method_are_required(self):
        self.assertFalse(self.plan([birth()], scope=' ').ok)
        self.assertFalse(self.plan([birth()], method='guess').ok)
        self.assertFalse(self.plan([birth()], method='study_note').ok)     # no research basis given
        self.assertTrue(self.plan([birth(comment='Research note.')], method='study_note').ok)

    def test_a_row_too_recent_for_the_privacy_rule_is_refused_by_the_check(self):
        plan = self.plan([birth(date_born='1 June 1950', date_registered='1950')])
        self.assertTrue(plan.ok)
        with tempfile.TemporaryDirectory() as tmp:
            problems = ca.stage(plan, self.dir, tmp)
        self.assertTrue(any('less than 100 years old' in p for p in problems), problems)

    def test_an_unknown_or_automatic_column_is_refused(self):
        self.assertFalse(self.plan([birth(row_id='CIV-B-x-1874-001')]).ok)
        self.assertFalse(self.plan([birth(favourite_colour='green')]).ok)

    def test_a_place_that_matches_no_townland_is_listed_for_the_user(self):
        plan = self.plan([birth(place_born='Nowhereatall', father_name='Hugh Zzzfake')])
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(ca.stage(plan, self.dir, tmp), [])
            places, surnames = ca.review_places(plan, tmp, TODAY)
        self.assertIn('Nowhereatall', places)
        self.assertIn('Zzzfake (none)', surnames)
        self.assertFalse([s for s in surnames if s.startswith('McGettigan')])     # a verified family needs no word from the user
        self.assertIn('For review, does not block: place', ca.show(plan, places, surnames))


if __name__ == '__main__':
    unittest.main()
