"""Tests for tools/civil_observations.py, the stage 2 derived layer of the civil records."""
import csv
import datetime
import tempfile
import unittest
from pathlib import Path

from tools import civil_observations as co
from tools import civil_records as cr

TODAY = datetime.date(2026, 11, 29)
HELD = {'aghlem': [('14271', 'Aghlem')], 'straness': [('14300', 'Straness')], 'tully': [('1', 'Tully'), ('2', 'Tully')],
        'loughkip': [('14283', 'Loughkip')]}
ALIASES = {'stranass': dict(alias='Stranass', logainm_id='14300', townland='Straness', status='proposed'),
           'leghowney': dict(alias='Leghowney', logainm_id='14281', townland='Leghawny', status='verified')}
FAMILIES = [dict(family_id='mccadden', label='McCadden', spellings=['McCadden', 'McAdden'], status='proposed'),
            dict(family_id='gildea', label='Gildea', spellings=['Gildea', 'Kildea'], status='verified'),
            dict(family_id='nope', label='Nope', spellings=['Nope', 'Pone'], status='rejected')]
DEFAULTS = {'B-1': dict(batch_id='B-1', surname='McCadden', basis='the study heading')}


class DateTests(unittest.TestCase):
    def test_dates_as_written(self):
        p = co.parse_date
        self.assertEqual(p('16th February 1878'), ('1878-02-16', 'day'))
        self.assertEqual(p('20 Sept 1879'), ('1879-09-20', 'day'))
        self.assertEqual(p('7 Feb 1890'), ('1890-02-07', 'day'))
        self.assertEqual(p('Twenty first August 1918'), ('1918-08-21', 'day'))
        self.assertEqual(p('Fourth February 1879'), ('1879-02-04', 'day'))
        self.assertEqual(p('Thirtieth September 1918'), ('1918-09-30', 'day'))
        self.assertEqual(p('Feb 1878'), ('1878-02', 'month'))
        self.assertEqual(p('1867'), ('1867', 'year'))

    def test_a_date_that_is_not_clear_is_left_empty_not_guessed(self):
        for text in ('', 'Twenty ninth February 1879', '31 Feb 1880', 'June', 'Decr. 18th'):
            self.assertEqual(co.parse_date(text), ('', 'none'), text)

    def test_a_day_in_words_is_not_taken_for_a_month(self):
        self.assertFalse(co.is_month('Second'))
        self.assertFalse(co.is_month('Tenth'))
        self.assertTrue(co.is_month('Sept'))
        self.assertTrue(co.is_month('March'))


class NameTests(unittest.TestCase):
    def test_names_split_as_recorded(self):
        s = co.split_name
        self.assertEqual(s('Owen McAdden'), ('Owen', 'McAdden', ''))
        self.assertEqual(s('James Mc Cadden'), ('James', 'Mc Cadden', ''))
        self.assertEqual(s('Mary Ann McCadden'), ('Mary Ann', 'McCadden', ''))
        self.assertEqual(s('Hugh O Boyle'), ('Hugh', 'O Boyle', ''))
        self.assertEqual(s('Owen'), ('Owen', '', ''))
        self.assertEqual(s('Mary Gaitins formerly McAna'), ('Mary', 'Gaitins', 'McAna'))
        self.assertEqual(s('N/A'), ('', '', ''))
        self.assertEqual(s(''), ('', '', ''))


class PlaceTests(unittest.TestCase):
    def test_places_resolve_without_guessing(self):
        r = lambda t: co.resolve_place(t, HELD, ALIASES)
        self.assertEqual(r('Aghlem'), ('14271', 'Aghlem', 'exact'))
        self.assertEqual(r('Lough Kip'), ('14283', 'Loughkip', 'exact'))
        self.assertEqual(r('Stranass'), ('14300', 'Straness', 'alias_proposed'))
        self.assertEqual(r('Leghowney'), ('14281', 'Leghawny', 'alias_verified'))
        self.assertEqual(r('Tully'), ('', '', 'ambiguous'))
        self.assertEqual(r('Auchlin'), ('', '', 'unmatched'))
        self.assertEqual(r(''), ('', '', ''))

    def test_a_rejected_alias_does_not_resolve(self):
        rows = {'x': dict(alias='X', logainm_id='1', townland='T', status='rejected')}
        self.assertEqual(co.resolve_place('X', {}, rows), ('', '', 'unmatched'))


class FamilyTests(unittest.TestCase):
    def test_families_by_dictionary_status(self):
        f = lambda s: co.family_of(s, FAMILIES)
        self.assertEqual(f('Kildea'), ('gildea', 'Gildea', 'verified'))
        self.assertEqual(f('McAdden'), ('mccadden', 'McCadden', 'proposed'))
        self.assertEqual(f('Mc Cadden'), ('mccadden', 'McCadden', 'proposed'))
        self.assertEqual(f('Pone'), ('', '', 'none'))
        self.assertEqual(f('Smith'), ('', '', 'none'))
        self.assertEqual(f(''), ('', '', ''))


def blank(name):
    return dict.fromkeys(cr.COLUMNS[name], '')


class ObservationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def write(self, name, rows):
        columns = cr.BATCH_COLUMNS if name == 'batches' else cr.COLUMNS[name]
        with (self.dir / (name + '.csv')).open('w', encoding='utf-8', newline='') as h:
            w = csv.DictWriter(h, columns, lineterminator='\n')
            w.writeheader()
            w.writerows(rows)

    def build(self, births=(), marriages=(), deaths=()):
        self.write('births', list(births))
        self.write('marriages', list(marriages))
        self.write('deaths', list(deaths))
        self.write('batches', [])
        return co.observations(self.dir, TODAY, HELD, ALIASES, FAMILIES, DEFAULTS)

    def test_a_study_birth_gives_child_father_and_mother(self):
        b = blank('births')
        b.update(row_id='CIV-B-prov-001', record_type='birth', provenance='study_note', batch_id='B-2',
                 date_born='20 Sept 1879', place_born='Aghlem', child_name='Mary McCadden', father_name='Owen',
                 mother_name='Mary Kelly')
        obs = {o['role']: o for o in self.build(births=[b])}
        self.assertEqual(set(obs), {'child', 'father', 'mother'})
        self.assertEqual(obs['child']['obs_id'], 'civil:CIV-B-prov-001:child')
        self.assertEqual(obs['child']['event_date_iso'], '1879-09-20')
        self.assertEqual(obs['child']['townland'], 'Aghlem')
        self.assertEqual(obs['child']['place_status'], 'exact')
        self.assertEqual(obs['father']['name_as_written'], 'Owen')
        self.assertEqual((obs['father']['surname_as_recorded'], obs['father']['surname_basis']), ('McCadden', 'child'))
        self.assertEqual(obs['mother']['surname_as_recorded'], 'Kelly')
        self.assertEqual(obs['mother']['family_status'], 'none')
        self.assertEqual(obs['child']['public'], 'yes')

    def test_a_father_given_as_na_has_no_surname_and_a_note(self):
        b = blank('births')
        b.update(row_id='CIV-B-prov-002', record_type='birth', provenance='study_note', batch_id='B-2',
                 date_born='1 Jan 1886', place_born='Laghy Hill', child_name='John McCadden', father_name='N/A',
                 mother_name='Mary McCadden')
        obs = {o['role']: o for o in self.build(births=[b])}
        self.assertEqual(obs['father']['surname_as_recorded'], '')
        self.assertIn('N/A', obs['father']['note'])

    def test_a_marriage_uses_the_study_heading_only_for_a_forename_alone(self):
        m = blank('marriages')
        m.update(row_id='CIV-M-prov-001', record_type='marriage', provenance='study_note', batch_id='B-1',
                 date_married='16 Feb 1874', groom_name='James', groom_residence='Stranass', groom_father_name='Patrick',
                 bride_name='Kitty Gallagher')
        obs = {o['role']: o for o in self.build(marriages=[m])}
        self.assertEqual(set(obs), {'groom', 'bride', 'groom_father'})
        self.assertEqual((obs['groom']['surname_as_recorded'], obs['groom']['surname_basis']), ('McCadden', 'study_heading'))
        self.assertEqual(obs['groom_father']['surname_as_recorded'], 'McCadden')
        self.assertEqual((obs['bride']['surname_as_recorded'], obs['bride']['surname_basis']), ('Gallagher', 'recorded'))
        self.assertEqual((obs['groom']['townland'], obs['groom']['place_status']), ('Straness', 'alias_proposed'))
        self.assertEqual(obs['groom']['place_role'], 'residence')
        self.assertEqual(obs['bride']['place_as_written'], '')
        self.assertEqual(obs['groom_father']['place_as_written'], '')

    def test_a_marriage_from_another_batch_gets_no_surname_it_was_not_given(self):
        m = blank('marriages')
        m.update(row_id='CIV-M-prov-002', record_type='marriage', provenance='study_note', batch_id='B-9',
                 date_married='16 Feb 1874', groom_name='James', bride_name='Kitty Gallagher')
        obs = {o['role']: o for o in self.build(marriages=[m])}
        self.assertEqual(obs['groom']['surname_as_recorded'], '')

    def test_a_death_has_the_deceased_and_the_informant(self):
        d = blank('deaths')
        d.update(row_id='CIV-D-prov-001', record_type='death', provenance='study_note', batch_id='B-2',
                 date_died='6 Jan 1933', place_died='Aghlem', name='Patrick McCadden', age='71',
                 informant='Andrew McCadden', informant_qualification='Son')
        obs = {o['role']: o for o in self.build(deaths=[d])}
        self.assertEqual(obs['deceased']['age_as_written'], '71')
        self.assertEqual(obs['informant']['relationship_as_written'], 'Son')
        self.assertEqual(obs['informant']['place_as_written'], '')
        self.assertEqual(obs['deceased']['townland'], 'Aghlem')

    def test_a_renamed_row_carries_the_old_observation_id(self):
        d = blank('deaths')
        d.update(row_id='CIV-D-laghey-1930-324', previous_row_id='CIV-D-prov-001', record_type='death',
                 provenance='image_read', batch_id='B-2', image_id='1', entry_no='324', date_died='June 1930', name='John Gallagher')
        o = self.build(deaths=[d])[0]
        self.assertEqual(o['obs_id'], 'civil:CIV-D-laghey-1930-324:deceased')
        self.assertEqual(o['previous_obs_id'], 'civil:CIV-D-prov-001:deceased')

    def test_a_recent_event_is_not_public_and_a_missing_date_is_not_public(self):
        d = blank('deaths')
        d.update(row_id='CIV-D-prov-001', record_type='death', provenance='study_note', batch_id='B-2',
                 date_died='3 March 1990', name='A B')
        e = dict(d, row_id='CIV-D-prov-002', date_died='')
        obs = self.build(deaths=[d, e])
        self.assertEqual([o['public'] for o in obs], ['no', 'no'])

    def test_the_review_lists_places_that_are_not_exact(self):
        b = blank('births')
        b.update(row_id='CIV-B-prov-001', record_type='birth', provenance='study_note', batch_id='B-2',
                 date_born='1 Jan 1886', place_born='Straness ', child_name='A B')
        c = dict(b, row_id='CIV-B-prov-002', place_born='Stranass')
        d = dict(b, row_id='CIV-B-prov-003', place_born='Aghlem')
        obs = self.build(births=[b, c, d])
        review = co.place_review(obs, ALIASES, HELD)
        self.assertEqual([(r['place_as_written'], r['place_status']) for r in review], [('Stranass', 'alias_proposed')])

    def test_the_real_derived_files_are_current_and_the_reference_is_valid(self):
        self.assertEqual(co.check_reference(), [])
        self.assertEqual(co.check_repo(), [])


if __name__ == '__main__':
    unittest.main()


class DeceasedFatherTests(unittest.TestCase):
    def test_a_deceased_marker_is_not_a_surname(self):
        from tools import civil_observations as co
        for written in ('John McGinty, Deceased', 'John McGinty Deceased', 'John McGinty (dead)'):
            self.assertEqual(co.split_name(written), ('John', 'McGinty', ''), written)
