"""WP1, civil records workflow integrity: acceptance by provenance and unresolved associations."""
import datetime
import pathlib
import tempfile
import unittest

from tools import civil_add as ca
from tools import civil_observations as co
from tools import civil_records as cr

TODAY = datetime.date(2026, 12, 4)


def intake(method, **kw):
    row = dict(kind='marriage', date_married='3 May 1890', groom_name='Test Zzyzx', bride_name='Ann Qqorp',
               groom_residence='Nowhere Village', comment='Research note: family table, row 1.')
    if method != 'study_note':
        row.update(registrar_district='Donegal', entry_no='900', image_id='999', church='Chapel',
                   source_url='https://example.org/r')
    row.update(kw)
    return row


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = self.tmp.name + '/src'
        pathlib.Path(self.dir).mkdir()
        for kind, columns in cr.COLUMNS.items():       # an empty set of source files: the real records are never read
            (pathlib.Path(self.dir) / (kind + '.csv')).write_text(','.join(columns) + '\n', encoding='utf-8')
        (pathlib.Path(self.dir) / 'batches.csv').write_text(','.join(cr.BATCH_COLUMNS) + '\n', encoding='utf-8')

    def plan(self, rows, method):
        return ca.plan_add(rows, self.dir, method, 'one record', today=TODAY)


class AcceptanceTests(Base):
    def test_every_provenance_is_accepted_with_unresolved_place_and_surnames(self):
        for method in cr.PROVENANCE:
            plan = self.plan([intake(method)], method)
            self.assertTrue(plan.ok, (method, plan.questions, plan.errors))
            with tempfile.TemporaryDirectory() as out:
                self.assertEqual(ca.stage(plan, self.dir, out), [], method)
                places, surnames = ca.review_places(plan, out, TODAY)
                self.assertEqual(places['Nowhere Village'][0], 'unmatched')
                self.assertEqual(surnames, ['Qqorp (none)', 'Zzyzx (none)'])
                obs = co.observations(directory=out)
                mine = [o for o in obs if o['surname_as_recorded'] == 'Zzyzx']
                self.assertEqual((mine[0]['logainm_id'], mine[0]['place_status']), ('', 'unmatched'))
                self.assertIn('Nowhere Village', [r['place_as_written'] for r in co.place_review(obs)])
                self.assertIn('Zzyzx', [r['surname_as_recorded'] for r in co.surname_review(obs)])
                self.assertEqual(obs, co.observations(directory=out))
            self.assertIn('does not block', ca.show(plan, places, surnames))

    def test_a_study_note_without_an_entry_takes_the_next_provisional_id(self):
        plan = self.plan([intake('study_note')], 'study_note')
        self.assertRegex(plan.new[0][1]['row_id'], r'^CIV-M-prov-\d{3}$')

    def test_a_study_note_needs_its_basis_a_date_and_names(self):
        for gap in ('comment', 'date_married', 'bride_name'):
            self.assertTrue(self.plan([intake('study_note', **{gap: ''})], 'study_note').questions, gap)

    def test_dates_must_exist_and_carry_a_year(self):
        for bad in ('31 February 1890', '3 May'):
            for method in ('study_note', 'image_read'):
                self.assertTrue(self.plan([intake(method, date_married=bad)], method).questions, bad)


class NoAgeLimitTests(Base):
    def test_a_recent_record_from_a_public_source_is_accepted(self):
        plan = self.plan([intake('study_note', date_married='3 May 1990')], 'study_note')
        with tempfile.TemporaryDirectory() as out:
            self.assertEqual(ca.stage(plan, self.dir, out), [])

    def test_a_birth_or_death_needs_no_registration_date(self):
        for kind, extra in (('birth', dict(date_born='3 May 1890', place_born='Aghlem', mother_name='Ann Qqorp')),
                            ('death', dict(date_died='3 May 1890', place_died='Aghlem', name='Ann Qqorp'))):
            row = dict(kind=kind, registrar_district='Donegal', entry_no='901', image_id='999', **extra)
            plan = self.plan([row], 'image_read')
            self.assertTrue(plan.ok, (plan.questions, plan.errors))
            new = plan.new[0][1]
            self.assertTrue(new['row_id'].endswith('-donegal-1890-901'))
            self.assertIn('No registration date read', new['comment'])


class ResearchQuestionTests(unittest.TestCase):
    def test_a_bad_research_question_row_fails(self):
        with tempfile.NamedTemporaryFile('w', suffix='.csv') as h:
            h.write(','.join(co.QUESTION_FIELDS) + '\nCIV-M-prov-999,witness,,maybe,,\n')
            h.flush()
            self.assertEqual(len(co.check_questions(h.name)), 5)


if __name__ == '__main__':
    unittest.main()
