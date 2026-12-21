"""Tests for tools/place_match.py, the one place matcher."""
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

from tools import civil_observations as co, civil_records as cr, place_match as pm

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'data/source/nli_parish/tawnawilly/normalised'))
import build_normalised as bn  # noqa: E402
import register_places_check as rpc  # noqa: E402
import register_surname_check as rsc  # noqa: E402

from tests import test_attach_census as tac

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

    def test_first_segment_is_opt_in_and_follows_the_same_rules(self):
        plain = lambda t: pm.resolve(t, HELD, ALIASES)
        seg = lambda t, **k: pm.resolve(t, HELD, ALIASES, first_segment=True, **k)
        self.assertEqual(plain('Straness, Donegal'), ('', '', 'unmatched'))
        self.assertEqual(seg('Straness, Donegal'), ('14300', 'Straness', 'exact'))
        self.assertEqual(seg('Stranass, Barnesmore'), ('14300', 'Straness', 'alias'))
        self.assertEqual(seg('Straness'), ('14300', 'Straness', 'exact'))
        self.assertEqual(seg('Nowhere, Donegal'), ('', '', 'unmatched'))
        self.assertEqual(seg(', Donegal'), ('', '', 'unmatched'))
        self.assertEqual(seg('Tully, Donegal'), ('', '', 'ambiguous'))
        self.assertEqual(seg('Tully, Donegal', prefer={'2'}), ('2', 'Tully', 'exact'))


class Check(unittest.TestCase):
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

    def check_rows(self, rows):
        with tempfile.TemporaryDirectory() as tmp:
            places = Path(tmp) / 'places.csv'
            places.write_text('place_type,name_en,logainm_id\ntownland,Straness,14300\nded,Clogher,900\n', encoding='utf-8')
            path = Path(tmp) / 'a.csv'
            with path.open('w', encoding='utf-8', newline='') as h:
                w = csv.DictWriter(h, pm.FIELDS, restval='')
                w.writeheader()
                for r in rows:
                    w.writerow(dict(authority='user', basis='x', **r))
            return pm.check(path, places)

    def test_an_id_that_is_not_a_townland_is_reported(self):
        msgs = self.check_rows([{'alias': 'Clog', 'logainm_id': '900', 'townland': 'Clogher'}])
        self.assertEqual(len(msgs), 1)
        self.assertIn('is a ded, not a townland', msgs[0])

    def test_a_townland_name_that_does_not_match_the_id_is_reported(self):
        msgs = self.check_rows([{'alias': 'Stranass', 'logainm_id': '14300', 'townland': 'Aghlem'}])
        self.assertEqual(len(msgs), 1)
        self.assertIn('townland is "Aghlem" but logainm_id 14300 is "Straness"', msgs[0])

    def test_a_correct_row_passes(self):
        self.assertEqual(self.check_rows([{'alias': 'Stranass', 'logainm_id': '14300', 'townland': 'Straness'}]), [])


class OneAliasThroughEverySource(unittest.TestCase):
    """The agreed spelling Stranass is Straness (Logainm 14300). Every source resolves it to that one ID."""
    ID = '14300'

    def test_census(self):
        h = tac.AttachCensusTests('test_exact_name_attaches_as_proposed_with_reference')
        h.setUp()
        self.addCleanup(h.doCleanups)
        h.places([dict(logainm_id=self.ID, name_en='Straness', place_type='townland', ded_id='900'),
                  dict(logainm_id='900', name_en='Clogher', place_type='ded', ded_id='')])
        h.census(1901, [h.p('Stranass')])
        h.run_attach()
        data = json.loads(h.case_file('straness', 'census.json').read_text(encoding='utf-8'))
        self.assertEqual(len(data['1901']), 1)
        match = json.loads(h.case_file('straness', 'census_match.json').read_text(encoding='utf-8'))
        self.assertEqual(match['years']['1901']['spellings'][0]['method'], 'reference_alias')

    def test_civil(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in cr.COLUMNS:
                with (Path(tmp) / (name + '.csv')).open('w', encoding='utf-8', newline='') as h:
                    w = csv.DictWriter(h, cr.COLUMNS[name], lineterminator='\n')
                    w.writeheader()
                    if name == 'births':
                        w.writerow(dict.fromkeys(cr.COLUMNS[name], '') | dict(
                            row_id='CIV-B-prov-001', record_type='birth', provenance='study_note', batch_id='B-2',
                            date_born='1 Jan 1886', place_born='Stranass', child_name='A B'))
            with (Path(tmp) / 'batches.csv').open('w', encoding='utf-8', newline='') as h:
                csv.DictWriter(h, cr.BATCH_COLUMNS).writeheader()
            child = [o for o in co.observations(Path(tmp)) if o['role'] == 'child'][0]
        self.assertEqual((child['logainm_id'], child['place_status']), (self.ID, 'alias'))

    def test_register(self):
        self.assertEqual(bn.Rules([]).townland('Stranass', []), ('Straness', 'verified', self.ID))

    def test_register_place_check_and_surname_check(self):
        status, name, _ = rpc.classify('Stranass', rpc.load())    # Straness is in Drumhome parish
        self.assertEqual((status, name), ('verified_alias', 'Straness'))
        index = rsc.place_index(pm.REGISTER_PARISH['tawnawilly'])
        self.assertEqual(rsc.resolve_place('Stranass', index), [self.ID])


class AliasesAreScopedToTheParish(unittest.TestCase):
    def test_an_alias_for_another_parish_is_not_a_verified_alias_here(self):
        ctx = rpc.load()                                   # Drumhome, civil parish 785
        for alias, target in (('Ardatole', 'Ardatowel'),):
            row = ctx.alias_rows[pm.key(alias)]
            self.assertNotIn(row['logainm_id'], ctx.parish_ids)
            status, _, _ = rpc.classify(alias, ctx)
            self.assertNotEqual(status, 'verified_alias', alias)
            self.assertNotIn(pm.key(alias), ctx.alias)
            self.assertEqual(row['townland'], target)

    def test_the_same_alias_is_verified_where_the_parish_holds_the_townland(self):
        parish = pm.townland_ids(civil_parish_id='784')    # Donegal parish: Ardatowel is its townland
        if '14235' in parish:
            ctx = rpc.load(parish_id='784')
            self.assertEqual(rpc.classify('Ardatole', ctx)[0:2], ('verified_alias', 'Ardatowel'))


class SharedNamesAreSettledByContext(unittest.TestCase):
    """Dromore, Milltown and Mullans each name two townlands. A source's own context decides, or nothing does."""
    held = pm.townlands()
    aliases = pm.aliases()
    drumhome = pm.townland_ids(civil_parish_id=pm.REGISTER_PARISH['drumhome'])
    donegal = pm.townland_ids(civil_parish_id=pm.REGISTER_PARISH['tawnawilly'])

    def test_without_context_they_are_ambiguous_and_nothing_is_attached(self):
        for name in ('Dromore', 'Milltown', 'Mullans'):
            self.assertEqual(pm.resolve(name, self.held, self.aliases), ('', '', 'ambiguous'), name)

    def test_the_drumhome_register_parish_settles_dromore_and_mullans(self):
        r = lambda n: pm.resolve(n, self.held, self.aliases, prefer=self.drumhome)
        self.assertEqual(r('Dromore')[0::2], ('13781', 'exact'))
        self.assertEqual(r('Mullans')[0::2], ('14296', 'exact'))

    def test_the_tawnawilly_register_parish_settles_milltown(self):
        self.assertEqual(pm.resolve('Milltown', self.held, self.aliases, prefer=self.donegal)[0::2], ('14244', 'exact'))
        rules = bn.Rules([])
        self.assertEqual(rules.townland('Milltown', [])[2], '14244')

    def test_a_parish_that_does_not_hold_the_name_does_not_guess(self):
        # Tawnawilly's parish holds neither Dromore nor Mullans, so they stay unattached there.
        for name in ('Dromore', 'Mullans'):
            self.assertEqual(pm.resolve(name, self.held, self.aliases, prefer=self.donegal)[2], 'ambiguous', name)
            self.assertEqual(bn.Rules([]).townland(name, [])[2], '')

    def test_a_census_ded_scope_settles_a_name_too(self):
        ded = {r['ded_id'] for r in pm.read_csv(pm.PLACES) if r['logainm_id'] == '13781'}
        scope = pm.townland_ids(ded_ids=ded)
        self.assertEqual(pm.resolve('Dromore', self.held, self.aliases, scope=scope)[0::2], ('13781', 'exact'))

    def test_the_register_checks_use_the_parish_too(self):
        ctx = rpc.load()
        self.assertEqual(rpc.classify('Dromore', ctx)[0:2], ('in_parish', 'Dromore'))
        index = rsc.place_index(pm.REGISTER_PARISH['drumhome'])
        self.assertEqual(rsc.resolve_place('Mullans', index), ['14296'])
        self.assertEqual(rsc.resolve_place('Dromore', index), ['13781'])


if __name__ == '__main__':
    unittest.main()
