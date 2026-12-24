"""Tests for tools/civil_story.py and the civil beats in tools/build_story.py (WP24)."""
import pathlib
import tempfile
import datetime
import json
import unittest
from unittest import mock

from tools import build_story as bs
from tools import civil_records as cr
from tools import civil_story as cs

TODAY = datetime.date(2026, 11, 29)
PLACE = {'townland': 'aghlem', 'name': 'Aghlem'}


def obs(row_id, kind, role, name, **kw):
    forename, _, surname = name.rpartition(' ')
    base = dict(row_id=row_id, record_type=kind, role=role, provenance='study_note', name_as_written=name,
                forename=forename or name, surname_as_recorded=surname if forename else '', 
                event_date_iso='1905-02-25', date_precision='day', logainm_id='14271', place_status='exact',
                age_as_written='')
    base.update(kw)
    return base


def birth(n, child, date, father='Owen McCadden', mother='Mary Kelly', **kw):
    d = dict(event_date_iso=date, **kw)
    return [obs(f'CIV-B-prov-{n:03d}', 'birth', 'child', child, **d),
            obs(f'CIV-B-prov-{n:03d}', 'birth', 'father', father, **d),
            obs(f'CIV-B-prov-{n:03d}', 'birth', 'mother', mother, **d)]


def death(n, who, date, age='', **kw):
    return [obs(f'CIV-D-prov-{n:03d}', 'death', 'deceased', who, event_date_iso=date, age_as_written=age, **kw)]


def marriage(n, groom, bride, date, groom_place='14271', **kw):
    return [obs(f'CIV-M-prov-{n:03d}', 'marriage', 'groom', groom, event_date_iso=date, logainm_id=groom_place, **kw),
            obs(f'CIV-M-prov-{n:03d}', 'marriage', 'bride', bride, event_date_iso=date, logainm_id='', place_status='')]


def events(rows, today=TODAY, questions=None):
    with mock.patch.object(cs, 'logainm_id', return_value='14271'):
        return cs.events_for('aghlem', today, observations=rows, questions=questions or {})


def thread(label='McCadden', spellings=('mccadden',), auto=True, i=7):
    return {'id': f'aghlem:family:{i:02d}', 'key': f'family-{i:02d}', 'label': label, 'auto': auto,
            'spellings': list(spellings), 'presence': {'first': 1901, 'last': 1926}, 'labels': [label], 'events': []}


class EventTests(unittest.TestCase):
    def test_a_birth_is_told_by_the_child_and_a_stated_place_is_not_doubtful(self):
        ev = events(birth(1, 'Mary McCadden', '1879-09-20'))
        self.assertEqual(len(ev), 1)
        e = ev[0]
        self.assertEqual(e['id'], 'aghlem:civil:CIV-B-prov-001:child')
        self.assertEqual(e['text'], 'Mary McCadden was born on 20 September 1879. Owen McCadden and Mary Kelly were the parents.')
        self.assertFalse(e['civil']['doubt'])
        self.assertEqual(e['civil']['family_key'], 'mccadden')

    def test_a_listed_alias_is_not_doubtful(self):
        ev = events(birth(1, 'Mary McCadden', '1879-09-20', place_status='alias'))
        self.assertFalse(ev[0]['civil']['doubt'])

    def test_a_marriage_residence_is_stated_whatever_the_provenance(self):
        for provenance in cr.PROVENANCE:
            ev = events(marriage(1, 'John McCadden', 'Mary Logue', '1909-12-30', provenance=provenance))
            self.assertEqual(len(ev), 1)
            self.assertFalse(ev[0]['civil']['doubt'], provenance)
            self.assertEqual(ev[0]['association']['basis'], 'civil_residence')
        self.assertEqual(ev[0]['text'], 'John McCadden married Mary Logue on 30 December 1909.')

    def test_an_age_of_nought_is_not_told(self):
        ev = events(death(1, 'Anthony McCadden', '1891-06-16', '0') + death(2, 'Patrick McCadden', '1933-01-06', '71'))
        self.assertEqual(ev[0]['text'], 'Anthony McCadden died on 16 June 1891.')
        self.assertEqual(ev[1]['text'], 'Patrick McCadden died on 6 January 1933, aged 71.')

    def test_other_townlands_are_left_out(self):
        rows = birth(1, 'Mary McCadden', '1879-09-20', logainm_id='99')
        self.assertEqual(events(rows), [])

    def test_a_row_with_no_placeable_date_is_left_out(self):
        self.assertEqual(events(death(1, 'Ann McCadden', '', '70', date_precision='none')), [])

    def test_a_year_only_date_is_told_as_a_year(self):
        ev = events(death(1, 'Ann McCadden', '1867', '', date_precision='year'))
        self.assertEqual(ev[0]['text'], 'Ann McCadden died in 1867.')
        self.assertTrue(ev[0]['approximate_sort'])


class AttachTests(unittest.TestCase):
    def test_events_join_the_thread_of_their_surname(self):
        t = thread()
        got, left = cs.attach([t], events(birth(1, 'Mary McCadden', '1879-09-20')))
        self.assertEqual(len(got), 1)
        self.assertEqual(left, [])
        self.assertEqual(len(t['civil']), 1)

    def test_a_surname_with_no_family_is_listed_and_not_given_a_new_family(self):
        t = thread()
        got, left = cs.attach([t], events(birth(1, 'Mary Breslin', '1879-09-20', father='Owen Breslin')))
        self.assertEqual(got, [])
        self.assertEqual(len(left), 1)
        self.assertIn('no family', left[0][1])
        self.assertNotIn('civil', t)

    def test_a_family_the_user_wrote_takes_civil_events_beside_its_own_beats(self):
        t = thread(auto=False)
        t['presence'] = {'first': 1901, 'last': 1926}
        got, left = cs.attach([t], events(birth(1, 'Mary McCadden', '1879-09-20')))
        self.assertEqual((len(got), left), (1, []))


class BeatTests(unittest.TestCase):
    def setUp(self):
        patch = mock.patch.object(cs, '_source_rows', return_value={})      # panels come from rows a test supplies, never the files
        patch.start()
        self.addCleanup(patch.stop)

    def beats(self, rows, questions=None, **tkw):
        t = thread(**tkw)
        cs.attach([t], events(rows, questions=questions))
        out = bs.civil_beats(t, PLACE)
        by_id = {e['id']: e for e in t.get('civil', [])}
        for b in out:
            self.assertEqual(bs.check_beat(b, by_id, set(by_id)), [], b['caption'])
        return out

    def test_each_child_is_a_beat_at_its_own_date(self):
        rows = birth(1, 'Mary McCadden', '1879-09-20') + birth(2, 'Joseph McCadden', '1890-02-07')
        out = self.beats(rows)
        self.assertEqual(len(out), 2)
        self.assertEqual([b['time']['label'] for b in out], ['20 September 1879', '7 February 1890'])
        self.assertEqual(out[0]['caption'], 'Mary McCadden was born on 20 September 1879. Owen McCadden and Mary Kelly were the parents.')
        for b in out:
            self.assertEqual(b['evidence']['certainty'], 'stated')
            self.assertEqual(len(b['evidence']['events']), 1)

    def test_children_born_on_one_day_to_the_same_parents_are_one_beat(self):
        rows = birth(1, 'Joseph McCadden', '1886-11-24') + birth(2, 'Andrew McCadden', '1886-11-24')
        out = self.beats(rows)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]['caption'], 'Joseph and Andrew were born on 24 November 1886. Owen McCadden and Mary Kelly were the parents.')
        self.assertEqual(len(out[0]['evidence']['events']), 2)

    def test_a_marriage_whose_partners_share_a_family_thread_is_one_beat_with_one_transcript(self):
        """Groom and bride are both McCadden, so both events land in the one thread: still one marriage (build_story
        once failed on 'duplicate beat ids', then showed the register entry twice in the transcript panel)."""
        both = lambda role: obs('CIV-M-prov-001', 'marriage', role, 'Owen McCadden' if role == 'groom' else 'Mary McCadden',
                                event_date_iso='1905-02-25')
        row = {'record_type': 'marriage', 'provenance': 'image_read', 'registrar_district': 'Laghey', 'entry_no': '44',
               'date_married': '25 February 1905', 'groom_name': 'Owen McCadden', 'bride_name': 'Mary McCadden'}
        with mock.patch.object(cs, '_source_rows', return_value={'CIV-M-prov-001': row}):
            out = self.beats([both('groom'), both('bride')])
        self.assertEqual(len(out), 1)
        self.assertEqual(len({b['id'] for b in out}), 1)
        self.assertEqual(len(out[0]['evidence']['events']), 2)
        panel = out[0]['transcript']
        self.assertEqual(panel['title'], 'Marriage register, Laghey district, 1905, entry 44')
        self.assertEqual([r for r in panel['rows'] if r.get('group')], [])
        refs = [r['ref'] for r in panel['rows']]
        self.assertEqual(refs.count('Groom'), 1)
        self.assertEqual(refs.count('Bride'), 1)

    def test_a_doubtful_place_says_possibly_once_in_each_beat_and_the_beat_is_possible(self):
        rows = birth(1, 'Mary McCadden', '1879-09-20') + birth(2, 'Joseph McCadden', '1890-02-07')
        q = {('CIV-B-prov-001', ''): 'Which place is meant?', ('CIV-B-prov-002', ''): 'Which place is meant?'}
        out = self.beats(rows, questions=q)
        self.assertEqual(len(out), 2)
        for b in out:
            self.assertEqual(b['evidence']['certainty'], 'possible')
            self.assertEqual(b['caption'].count('possibly'), 1)
            self.assertTrue(b['caption'].endswith('The birth was possibly at Aghlem.'))

    def test_a_study_note_marriage_is_told_without_a_qualifier(self):
        out = self.beats(marriage(1, 'John McCadden', 'Mary Logue', '1909-12-30'))
        self.assertEqual(out[0]['caption'], 'John McCadden married Mary Logue on 30 December 1909.')
        self.assertEqual(out[0]['evidence']['certainty'], 'stated')

    def test_an_open_research_question_is_told_with_possibly_in_any_provenance(self):
        q = {('CIV-M-prov-001', 'groom'): 'Whose residence does the note give?'}
        out = self.beats(marriage(1, 'John McCadden', 'Mary Logue', '1909-12-30', provenance='image_checked'), questions=q)
        self.assertEqual(out[0]['caption'], 'John McCadden married Mary Logue on 30 December 1909. John was possibly living in Aghlem.')

    def test_certainty_is_never_mixed_in_one_beat(self):
        rows = birth(1, 'Mary McCadden', '1879-09-20') + birth(2, 'Joseph McCadden', '1890-02-07')
        out = self.beats(rows, questions={('CIV-B-prov-002', ''): 'Which place is meant?'})
        self.assertEqual(sorted(b['evidence']['certainty'] for b in out), ['possible', 'stated'])

    def test_deaths_of_one_year_are_a_beat_each(self):
        rows = death(1, 'Andrew McCadden', '1904-01-07') + death(2, 'Patrick McCadden', '1904-11-01', '96')
        out = self.beats(rows)
        self.assertEqual([b['caption'] for b in out], ['Andrew McCadden died on 7 January 1904.',
                                                       'Patrick McCadden died on 1 November 1904, aged 96.'])

    def test_a_long_family_is_a_beat_for_each_child(self):
        rows = []
        for i in range(8):
            rows += birth(i + 1, f'Child{i} McCadden', f'{1880 + i}-03-01')
        self.assertEqual(len(self.beats(rows)), 8)

    def test_beat_ids_are_unique_and_the_beats_keep_time_order(self):
        rows = (birth(1, 'Mary McCadden', '1879-09-20') + death(2, 'Patrick McCadden', '1933-01-06', '71')
                + marriage(3, 'John McCadden', 'Mary Logue', '1909-12-30'))
        out = self.beats(rows)
        ids = [b['id'] for b in out]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual([b['time']['sort'] for b in out], sorted(b['time']['sort'] for b in out))


class SummaryTests(unittest.TestCase):
    def test_the_overview_counts_each_record_once_and_says_how_many_are_only_possible(self):
        evs = events(birth(1, 'Mary McCadden', '1879-09-20') + death(2, 'Patrick McCadden', '1933-01-06', '71')
                     + marriage(3, 'John McCadden', 'Mary Logue', '1909-12-30'),
                     questions={('CIV-M-prov-003', ''): 'Whose residence?'})
        ev = cs.summary_event('aghlem', evs, 'Aghlem')
        self.assertEqual(ev['counts'], {'births': 1, 'marriages': 1, 'deaths': 1})
        self.assertEqual(ev['doubtful'], 1)
        b = bs.civil_summary_beat(ev, PLACE)
        self.assertEqual(b['caption'], 'The civil records gathered so far name Aghlem in one birth, one marriage and one death, '
                                       'between 1879 and 1933. One of them is possibly at Aghlem.')
        self.assertEqual(b['evidence']['certainty'], 'possible')
        self.assertEqual(bs.check_beat(b, {ev['id']: ev}, {ev['id']}), [])

    def test_the_overview_lists_each_record_and_opens_what_is_held(self):
        rows = (birth(1, 'Mary McCadden', '1879-09-20') + death(2, 'Patrick McCadden', '1933-01-06', '71')
                + marriage(3, 'John McCadden', 'Mary Logue', '1909-12-30'))
        evs = events(rows)
        held = {'title': 'held', 'rows': []}
        with mock.patch.object(cs, 'civil_transcript', return_value=held):
            b = bs.civil_summary_beat(cs.summary_event('aghlem', evs, 'Aghlem'), PLACE, evs)
        lines = [(r['ref'], r['name']) for r in b['transcript']['rows']]
        self.assertEqual(lines, [('', 'Births'), ('1879', 'Mary McCadden'),
                                 ('', 'Marriages'), ('1909', 'John McCadden and Mary Logue'),
                                 ('', 'Deaths'), ('1933', 'Patrick McCadden')])
        self.assertEqual([r['record'] for r in b['transcript']['rows'] if not r.get('group')], [held] * 3)

    def test_a_marriage_reads_the_same_in_both_families(self):
        rows = marriage(3, 'John McCadden', 'Mary Logue', '1909-12-30')
        self.assertEqual({e['text'] for e in events(rows)}, {e['text'] for e in events(rows)[:1]})
        for e in events(rows):
            self.assertTrue(e['text'].startswith('John McCadden married Mary Logue'))

    def test_a_register_page_in_the_library_is_offered_with_its_credit(self):
        row = {'record_type': 'marriage', 'image_id': '08268643', 'entry_no': '4', 'groom_name': 'Thomas Kelly',
               'bride_name': 'Margaret Carr', 'date_married': '7th February 1864', 'registrar_district': 'Donegal'}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(cs, 'ROOT', pathlib.Path(tmp)):
            folder = pathlib.Path(tmp, 'docs', 'media', 'sources', 'civil-registers')
            folder.mkdir(parents=True)
            (folder / 'civil-marriage-08268643.jpg').write_bytes(b'')
            image = cs.register_images([row])[0]
            self.assertEqual(image['file'], 'sources/civil-registers/civil-marriage-08268643.jpg')
            self.assertEqual(image['credit'], 'Civil Marriage Register entry for Thomas Kelly and Margaret Carr, 7th February 1864, '
                             'Donegal district, Group Registration ID 08268643. Image courtesy of the General Register Office.')
            self.assertEqual(cs.register_images([dict(row, image_id='00000000')]), [])

    def test_the_crop_of_an_entry_is_used_instead_of_the_whole_page(self):
        row = {'record_type': 'marriage', 'image_id': '05935569', 'entry_no': '9', 'groom_name': 'Patrick McGettigan',
               'bride_name': 'Cassie Gillespie', 'date_married': '7 February 1887', 'registrar_district': 'Donegal'}
        image = cs.register_images([row])[0]
        self.assertEqual(image['file'], 'sources/civil-registers/civil-marriage-05935569-9.jpg')
        self.assertEqual(image['alt'], 'Entry 9 in the civil marriage register')

    def test_no_events_make_no_overview(self):
        self.assertIsNone(cs.summary_event('aghlem', [], 'Aghlem'))


class VerifiedAliasTests(unittest.TestCase):
    def test_a_study_note_marriage_at_a_verified_alias_is_stated_without_possibly(self):
        """Regression: a study_note marriage whose residence is a verified alias was captioned 'possibly living'."""
        rows = marriage(11, 'Margaret McCadden', 'Bernard Trower', '1885-01-25', place_status='alias')
        evs = events(rows)
        self.assertFalse(evs[0]['civil']['doubt'])
        t = thread()
        cs.attach([t], evs)
        with mock.patch.object(cs, '_source_rows', return_value={}):
            beats = bs.civil_beats(t, PLACE)
        self.assertEqual([b['caption'] for b in beats], ['Margaret McCadden married Bernard Trower on 25 January 1885.'])
        self.assertEqual(beats[0]['evidence']['certainty'], 'stated')


class WorkflowRefinementTests(unittest.TestCase):
    """A valid civil record reaches the townland summary, the intro years and the family header and beat (2026-11-30)."""

    def test_an_earlier_marriage_moves_the_start_of_the_story(self):
        self.assertEqual(bs.widen_span('1901', '1926', [1870, 1897]), ('1870', '1926'))

    def test_a_later_death_moves_the_end_of_the_story(self):
        self.assertEqual(bs.widen_span('1825', '1926', [1950]), ('1825', '1950'))

    def test_a_record_inside_the_span_changes_nothing(self):
        self.assertEqual(bs.widen_span('1825', '1926', [1897]), ('1825', '1926'))
        self.assertEqual(bs.widen_span('1901', '1926', []), ('1901', '1926'))

    def test_a_decade_label_is_widened_by_its_year(self):
        self.assertEqual(bs.widen_span('the 1850s', '1926', [1848]), ('1848', '1926'))

    def test_the_family_header_names_the_civil_source(self):
        c = {'kind': 'marriage', 'row_id': 'CIV-M-donegal-1897-212', 'year': 1897, 'doubt': False}
        self.assertEqual(bs.civil_sentence({'civil': [{'civil': c}, {'civil': dict(c)}]}),
                         ' The civil registers add one marriage, in 1897.')

    def test_a_possible_record_is_not_counted_in_the_header(self):
        c = {'kind': 'marriage', 'row_id': 'CIV-M-prov-001', 'year': 1897, 'doubt': True}
        self.assertEqual(bs.civil_sentence({'civil': [{'civil': c}]}), '')

    def test_a_family_the_user_wrote_takes_its_civil_events(self):
        thread = {'id': 'x:family:01', 'label': 'McAnaw', 'auto': False, 'presence': {'first': 1901, 'last': 1926},
                  'spellings': ['mcanaw']}
        ev = {'id': 'e1', 'civil': {'family_key': 'mcanaw'}}
        attached, left = cs.attach([thread], [ev])
        self.assertEqual((len(attached), left), (1, []))
        self.assertEqual(thread['civil'], [ev])


class CivilPanelTests(unittest.TestCase):
    ROW = {'row_id': 'CIV-M-x-1897-1', 'record_type': 'marriage', 'provenance': 'image_checked', 'entry_no': '1', 'registrar_district': 'Donegal',
           'date_married': '10 July 1897', 'church': 'Roman Catholic Chapel of Donegal', 'minister': 'Hugh McFadden',
           'groom_name': 'Michael McAnaw', 'groom_age': 'full', 'groom_condition': 'Bachelor', 'groom_rank': 'Farmer',
           'groom_residence': 'Driminin', 'groom_father_name': 'John McNaw', 'groom_father_rank': 'Farmer',
           'bride_name': 'Margaret McGinty', 'bride_age': 'full', 'bride_condition': 'Spinster', 'bride_rank': '',
           'bride_residence': 'Driminin', 'bride_father_name': 'John McGinty, Deceased', 'bride_father_rank': 'Farmer',
           'witness_1': 'Owen Gillespie', 'witness_2': 'Mary McAnaw'}

    def setUp(self):
        self._rows = cs._source_rows
        self.rows = {self.ROW['row_id']: dict(self.ROW)}
        cs._source_rows = lambda: self.rows

    def tearDown(self):
        cs._source_rows = self._rows

    def panel(self, *ids):
        t = cs.civil_transcript(list(ids))
        return t, {r['ref']: r['name'] for r in t['rows']}

    def test_the_entry_is_given_as_written_without_an_image(self):
        t, rows = self.panel('CIV-M-x-1897-1')
        self.assertEqual(t['title'], 'Marriage register, Donegal district, 1897, entry 1')
        self.assertEqual(rows['Groom'], 'Michael McAnaw, age full, Bachelor, Farmer, Driminin')
        self.assertEqual(rows['Bride'], 'Margaret McGinty, age full, Spinster, Driminin')
        self.assertEqual(rows['Witnesses'], 'Owen Gillespie and Mary McAnaw')
        self.assertNotIn('image', ' '.join(t))

    def test_a_study_note_shows_only_what_it_holds_and_is_not_called_a_register(self):
        self.rows['n'] = {'record_type': 'marriage', 'provenance': 'study_note', 'date_married': '25 Jan 1885',
                          'bride_name': 'Margaret', 'bride_residence': 'Stranass', 'groom_name': 'Bernard Trower'}
        t, rows = self.panel('n')
        self.assertEqual(t['title'], 'Marriage: research note, 1885')
        self.assertEqual(rows, {'Married': '25 Jan 1885', 'Groom': 'Bernard Trower', 'Bride': 'Margaret, Stranass'})
        self.assertIn('not a transcription', t['credit'])

    def test_births_and_deaths_have_panels_and_two_children_share_one(self):
        for i, child in (('a', 'Joseph'), ('b', 'Andrew')):
            self.rows[i] = {'record_type': 'birth', 'provenance': 'study_note', 'date_born': '24 Nov 1886',
                            'child_name': child, 'father_name': 'N/A'}
        t = cs.civil_transcript(['a', 'b'])
        self.assertEqual(t['title'], 'Birth records')
        self.assertEqual([r['name'] for r in t['rows'] if r['ref'] == 'Child'], ['Joseph', 'Andrew'])
        self.assertFalse([r for r in t['rows'] if r['ref'] == 'Father'])
        self.rows['d'] = {'record_type': 'death', 'provenance': 'study_note', 'date_died': '6 Jan 1933', 'age': '71'}
        self.assertEqual(self.panel('d')[1], {'Died': '6 Jan 1933', 'Age': '71'})

    def test_a_row_given_twice_is_shown_once(self):
        t, rows = self.panel('CIV-M-x-1897-1', 'CIV-M-x-1897-1')
        self.assertEqual(t['title'], 'Marriage register, Donegal district, 1897, entry 1')
        self.assertEqual([r for r in t['rows'] if r.get('group')], [])
        self.assertEqual([r['ref'] for r in t['rows']].count('Groom'), 1)

class FamilyInclusionTests(unittest.TestCase):
    """What happens to a civil record whose surname has no thread."""

    class Labels:
        def __call__(self, surname):
            return surname

        def spellings_of(self, label):
            return set()

    def breslin(self):
        return events(birth(1, 'Mary Breslin', '1879-09-20', father='Owen Breslin'))

    def test_a_civil_only_surname_gets_its_own_thread_and_joins_no_other(self):
        threads = [thread()]
        left, added = bs.join_civil(threads, self.breslin(), self.Labels(), 'aghlem')
        self.assertEqual((left, added), ([], 1))
        self.assertNotIn('civil', threads[0])
        self.assertEqual((threads[1]['label'], len(threads[1]['civil'])), ('Breslin', 1))

    def test_a_townland_with_no_threads_takes_them_from_civil_surnames(self):
        threads = []
        left, added = bs.join_civil(threads, self.breslin(), self.Labels(), 'aghlem')
        self.assertEqual((left, added, threads[0]['label']), ([], 1, 'Breslin'))
        fam = {'threads': [], 'civil': self.breslin(), 'names': {'labels': self.Labels(), 'families': 0}}
        census = [{'id': f'aghlem:census:{y}', 'type': 'census', 'date': {'kind': 'year', 'label': y, 'iso': y},
                   'sort': y + '-01-01', 'text': '2 people in 1 households.', 'title': y, 'people': [], 'media': [],
                   'association': {'basis': 'census', 'label': 'x'}, 'source': {'label': 'x', 'url': '', 'reference': 'x'}}
                  for y in ('1901', '1911')]
        doc = bs.generate('Aghlem', 'aghlem', {}, census, today=TODAY, fam=fam)[0]
        self.assertIn('familycivil', [b['kind'] for c in doc['chapters'] for b in c['beats']])
        self.assertEqual([t['label'] for t in fam['threads']], ['Breslin'])

    def test_without_a_way_to_name_a_family_the_event_is_listed_and_not_matched(self):
        threads = [thread()]
        left, added = bs.join_civil(threads, self.breslin())
        self.assertEqual((len(left), added, len(threads)), (1, 0, 1))


if __name__ == '__main__':
    unittest.main()
