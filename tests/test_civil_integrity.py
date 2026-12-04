"""WP1, civil records workflow integrity: acceptance by provenance, unresolved associations, privacy dates."""
import datetime
import shutil
import tempfile
import unittest
from unittest import mock

from tools import civil_add as ca
from tools import civil_dates as cd
from tools import civil_observations as co
from tools import civil_records as cr
from tools import civil_story as cs

TODAY = datetime.date(2026, 12, 4)
D = datetime.date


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
        shutil.copytree(cr.DIR, self.dir)

    def plan(self, rows, method):
        return ca.plan_add(rows, self.dir, method, 'one record', today=TODAY)


class AcceptanceTests(Base):
    def test_every_provenance_is_accepted_with_unresolved_place_and_surnames(self):
        for method in cr.PROVENANCE:
            plan = self.plan([intake(method)], method)
            self.assertTrue(plan.ok, (method, plan.questions, plan.errors))
            with tempfile.TemporaryDirectory() as out:
                self.assertEqual(ca.stage(plan, self.dir, out, TODAY), [], method)
                places, surnames = ca.review_places(plan, out, TODAY)
                self.assertEqual(places['Nowhere Village'][0], 'unmatched')
                self.assertEqual(surnames, ['Qqorp (none)', 'Zzyzx (none)'])
                obs = co.observations(directory=out, today=TODAY)
                mine = [o for o in obs if o['surname_as_recorded'] == 'Zzyzx']
                self.assertEqual((mine[0]['logainm_id'], mine[0]['place_status']), ('', 'unmatched'))
                self.assertIn('Nowhere Village', [r['place_as_written'] for r in co.place_review(obs)])
                self.assertIn('Zzyzx', [r['surname_as_recorded'] for r in co.surname_review(obs)])
                self.assertEqual(obs, co.observations(directory=out, today=TODAY))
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


class PrivacyDateTests(unittest.TestCase):
    def test_before_on_and_after_the_anniversary(self):
        for kind, text, first in (('births', '4 December 1926', D(2026, 12, 4)),
                                  ('marriages', 'Fourth December 1951', D(2026, 12, 4)),
                                  ('deaths', '4th Dec 1976', D(2026, 12, 4))):
            self.assertFalse(cd.eligible(text, kind, first - datetime.timedelta(1)), kind)
            self.assertTrue(cd.eligible(text, kind, first), kind)
            self.assertTrue(cd.eligible(text, kind, first + datetime.timedelta(1)), kind)

    def test_partial_dates_use_the_latest_day_they_could_be(self):
        for text, first in (('December 1976', D(2026, 12, 31)), ('1976', D(2026, 12, 31)), ('1976-12', D(2026, 12, 31)),
                            ('1976-12-04', D(2026, 12, 4)), ('3 or 4 May 1976', D(2026, 5, 31)),
                            ('May or June 1976', D(2026, 12, 31)), ('1975 or 1976', D(2026, 12, 31)),
                            ('29 February 1976', D(2026, 3, 1))):
            self.assertEqual(cd.eligible_from(text, 'deaths'), first, text)
        self.assertIsNone(cd.eligible_from('May', 'deaths'))
        self.assertFalse(cd.eligible('', 'deaths', TODAY))

    def test_source_check_observations_and_story_agree(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = tmp + '/src'
            shutil.copytree(cr.DIR, src)
            row = intake('study_note', date_married='4 December 1951', groom_residence='Aghlem')
            plan = ca.plan_add([row], src, 'study_note', 'one record', today=TODAY)
            ca.apply_plan(plan, src)
            rid = plan.new[0][1]['row_id']
            for today, ok in ((D(2026, 12, 3), False), (D(2026, 12, 4), True)):
                self.assertEqual(not any(rid in e for e in cr.check(src, today)), ok)
                obs = co.observations(directory=src, today=today)
                self.assertEqual([o for o in obs if o['obs_id'] == f'civil:{rid}:groom'][0]['public'], 'yes' if ok else 'no')
                forced = [dict(o, public='yes') for o in obs if o['row_id'] == rid]
                with mock.patch.object(cs, 'logainm_id', return_value='14271'):
                    self.assertEqual(bool(cs.events_for('aghlem', today, forced, {})), ok)


class ResearchQuestionTests(unittest.TestCase):
    def test_the_committed_file_passes_and_a_bad_row_fails(self):
        self.assertEqual(co.check_questions(), [])
        with tempfile.NamedTemporaryFile('w', suffix='.csv') as h:
            h.write(','.join(co.QUESTION_FIELDS) + '\nCIV-M-prov-999,witness,,maybe,,\n')
            h.flush()
            self.assertEqual(len(co.check_questions(h.name)), 5)


if __name__ == '__main__':
    unittest.main()
