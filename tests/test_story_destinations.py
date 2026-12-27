"""The exploration hub: which destinations a story offers, and moving between them (TOWNLAND_STORY_SPEC 0.1)."""
import tempfile
import unittest
from pathlib import Path

from tools import build_story as bd, story_destinations as sd
from tests.test_build_story import PLACE, TODAY, build, census, sync_playwright


def rows(sizes, surname='Kelly'):
    return [{'h': h, 's': surname, 'f': f'P{h}x{k}', 'a': 30 + k, 'x': 'M', 'r': 'Head of Family' if k == 0 else 'Son'}
            for h, n in enumerate(sizes, 1) for k in range(n)]


def counted(year, sizes):
    e = census(year, sum(sizes), len(sizes))
    e['household_sizes'] = list(sizes)
    return e


def thread(n, label):
    fid = f'cullionboy:family:{n:02d}'
    pres = {'id': f'cullionboy:familypresence:{n:02d}', 'type': 'family_presence', 'milestone': False,
            'date': {'kind': 'range', 'label': '1901 to 1911', 'iso': '1901'}, 'sort': '1901-01-01',
            'approximate_sort': True, 'title': f'The {label} family', 'text': 'In the records from 1901 to 1911.',
            'people': [], 'media': [], 'first': 1901, 'last': 1911,
            'association': {'basis': 'census_surname', 'label': ''}}
    ev = {'id': f'cullionboy:familycensus:{n:02d}:1901', 'type': 'family_census', 'milestone': False,
          'date': {'kind': 'year', 'label': '1901', 'iso': '1901'}, 'sort': '1901-04-01', 'approximate_sort': True,
          'title': 'x', 'text': f'1 {label} household, headed by Hugh.', 'people': [], 'media': [],
          'groups': [(label, ['Hugh'])], 'association': {'basis': 'census_surname', 'label': ''},
          'source': {'label': 'Census', 'url': '', 'reference': '1901'}}
    return {'id': fid, 'label': label, 'labels': [label], 'presence': pres, 'start_sort': '1901-01-01',
            'span': 10, 'sources': 2, 'households': 1, 'events': [ev], 'auto': True}


def story(events, census_rows=None, families=()):
    fam = {'names': {'families': len(families)}, 'threads': [thread(n, x) for n, x in enumerate(families, 1)],
           'highlights': [], 'register': None}
    doc, _ = bd.generate('Cullionboy', 'cullionboy', PLACE, events, today=TODAY, fam=fam, census_rows=census_rows)
    extra = [e for t in fam['threads'] for e in [t['presence']] + t['events']]
    extra += [h for e in events if e['type'] == 'census'
              for h in sd.household_events('cullionboy', e, (census_rows or {}).get(e['date']['label']))]
    return doc, events + extra


def kinds(doc):
    return [d['type'] for d in bd.explore_block(doc)['destinations']]


BOTH = [counted(1901, [3, 2]), counted(1911, [4])]
HELD = {'1901': rows([3, 2]), '1911': rows([4])}


class AvailabilityTests(unittest.TestCase):
    def test_several_one_and_no_family_stories(self):
        for names in (('Kelly', 'Sweeny'), ('Kelly',), ()):
            doc, _ = story(BOTH, HELD, names)
            ex = bd.explore_block(doc)
            self.assertEqual([d['label'] for d in ex['destinations'] if d['type'] == 'family'], list(names))
            self.assertEqual('people' in [g['id'] for g in ex['groups']], bool(names))

    def test_a_surname_in_a_return_is_not_a_family_destination(self):
        doc, _ = story(BOTH, HELD)
        self.assertNotIn('family', kinds(doc))

    def test_each_return_is_offered_with_a_household_moment_each(self):
        doc, events = story(BOTH, HELD)
        found = [d for d in bd.explore_block(doc)['destinations'] if d['type'] == 'census']
        self.assertEqual([d['label'] for d in found], ['1901 census, house by house', '1911 census, house by house'])
        self.assertEqual(len(found[0]['beats']), 3)                                      # the list and two houses
        self.assertEqual(bd.check_document(doc, events, 0), [])

    def test_a_year_with_no_return_has_no_destination(self):
        doc, _ = story([counted(1911, [4]), counted(1926, [2])], {'1911': rows([4]), '1926': rows([2])})
        found = [d['label'] for d in bd.explore_block(doc)['destinations'] if d['type'] == 'census']
        self.assertEqual(found, ['1911 census, house by house', '1926 census, house by house'])

    def test_a_missing_age_is_left_blank(self):
        held = rows([2])
        held[1]['a'] = None
        ev = bd.sd.household_events('x', counted(1901, [2]), held)[0]
        self.assertEqual(bd.sd.household_transcript(ev, 'X')['rows'][1]['rent'], '')

    def test_empty_or_incomplete_returns_are_not_offered(self):
        unnamed = rows([3, 2])
        unnamed[1].update(f='', s='')
        unnumbered = rows([3, 2])
        for p in unnumbered[3:]:
            p['h'] = ''
        for held in (None, [], rows([3]), unnamed, unnumbered):
            doc, _ = story(BOTH, {'1901': held})
            self.assertNotIn('census', kinds(doc), held)

    def test_valuation_needs_something_to_look_at(self):
        beat = {'id': 'x:v', 'kind': 'valuation'}
        doc = {'slug': 'x', 'chapters': [{'beats': [beat]}]}
        self.assertEqual(kinds(doc), [])
        beat['transcript'] = {'rows': [{'ref': '1', 'name': 'A'}]}
        self.assertEqual(kinds(doc), ['valuation'])

    def test_photographs_stand_without_family_stories_and_groups_are_never_empty(self):
        doc = {'slug': 'x', 'chapters': [{'beats': [{'id': 'x:p', 'kind': 'photo', 'media': [{}]}]}]}
        ex = bd.explore_block(doc)
        self.assertEqual([d['type'] for d in ex['destinations']], ['photographs'])
        self.assertEqual([g['id'] for g in ex['groups']], ['visual'])
        self.assertEqual(ex['intro'], 'Having explored the townland and its history, you can now discover more '
                                      'through its photographs.')

    def test_nothing_to_explore_is_an_empty_hub(self):
        self.assertEqual(bd.explore_block({'slug': 'x', 'chapters': []}),
                         {'intro': '', 'groups': [], 'destinations': []})

    def test_household_rows_are_not_changed(self):
        held = rows([3, 2])
        before = [dict(p) for p in held]
        story(BOTH, {'1901': held})
        self.assertEqual(held, before)


@unittest.skipIf(sync_playwright is None, 'Playwright is not installed')
class NavigationTests(unittest.TestCase):
    def run_page(self, check, width=390, reduce=True):
        doc, events = story(BOTH, HELD, ('Kelly', 'Sweeny'))
        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
            f = Path(tmp) / 'story.html'
            f.write_text(bd.render_page(doc, {'rows': []}, events=events), encoding='utf-8')
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={'width': width, 'height': 800},
                                    reduced_motion='reduce' if reduce else 'no-preference')
            errors = []
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.goto('file://' + str(f))
            page.wait_for_timeout(300)
            check(page)
            self.assertEqual(errors, [])
            browser.close()

    def to_hub(self, page):
        for _ in range(12):
            if page.is_visible('#hub'):
                return
            page.click('#next')
        self.fail('the townland story never reached the hub')

    def open_hub(self, page):
        # no Explore button: the hub is reached by stepping past the last moment of the arc (or its Explore more card)
        if not page.is_visible('#hub'):
            self.to_hub(page)

    def current(self, page):
        return page.locator('.card.cur').inner_text()

    def test_the_townland_story_ends_at_the_hub_with_nothing_chosen(self):
        def check(page):
            self.to_hub(page)
            self.assertNotIn('family%3A', page.evaluate('location.hash'))
            self.assertEqual(page.locator('#hubgroups .chip[data-type="family"]').count(), 2)
            page.set_viewport_size({'width': page.viewport_size['width'], 'height': 360})
            page.click('#hubclose')
            self.open_hub(page)                             # a long hub opens at its introduction
            self.assertEqual(page.eval_on_selector('.hubbox', 'e => e.scrollTop'), 0)
        for width in (390, 1280):
            self.run_page(check, width)

    def test_switching_families_and_returning(self):
        def check(page):
            for n, name in ((0, 'Kelly'), (1, 'Sweeny')):
                self.open_hub(page)
                page.locator('#hubgroups .chip[data-type="family"]').nth(n).click()
                self.assertIn(name, self.current(page))
                self.assertTrue(page.is_disabled('#prev'))
                page.click('#next')                        # the header, then the 1901 household
                page.click('#next')                        # past its last moment is the hub
                self.assertTrue(page.is_visible('#hub'))
                page.click('#hubclose')
            self.open_hub(page)
            page.click('#hubhome')
        self.run_page(check)

    def test_a_household_is_chosen_from_the_1901_list_and_survives_a_refresh(self):
        def check(page):
            self.open_hub(page)
            page.click('#hubgroups .chip[data-type="census"]')
            page.locator('.sheet tr.pickable').nth(1).click()
            self.assertIn('1901', self.current(page))
            before, address = self.current(page), page.evaluate('location.hash')
            page.reload()
            page.wait_for_timeout(300)
            self.assertEqual((self.current(page), page.evaluate('location.hash')), (before, address))
            self.open_hub(page)
            page.reload()
            page.wait_for_timeout(300)
            self.assertTrue(page.is_visible('#hub'))
        self.run_page(check)

    def test_an_old_link_to_a_removed_moment_opens_the_start(self):
        def check(page):
            page.evaluate("location.hash='#beat=gone'")
            page.reload()
            page.wait_for_timeout(300)
        self.run_page(check)


if __name__ == '__main__':
    unittest.main()
