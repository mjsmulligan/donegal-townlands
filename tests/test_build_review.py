"""The Credits page and review pages: every source row is shown once, and images and links resolve."""
import csv, re, unittest
from tools import build_review as br, review_evidence as ev


class ReviewPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = br.build()

    def test_every_source_row_is_on_one_page_in_file_order(self):
        for slug, _, _, _, _, _ in br.COLLECTIONS:
            parish, kind = slug.split('-')
            path = (f'data/source/civil_records/{kind}.csv' if parish == 'civil'
                    else f'data/source/nli_parish/{parish}/raw/{slug.replace("-", "_")}_raw.csv')
            with open(br.ROOT / path, encoding='utf-8-sig', newline='') as h:
                want = [r['row_id'] for r in csv.DictReader(h)]
            got, number = [], 1
            while f'review/{slug}-{number}.html' in self.pages:
                found = re.findall(r'<article class="rec" id="([^"]+)"', self.pages[f'review/{slug}-{number}.html'])
                self.assertLessEqual(len(found), br.PER_PAGE)
                got += found
                number += 1
            self.assertEqual(got, want, slug)

    def test_images_and_page_links_exist(self):
        for name, text in self.pages.items():
            folder = (br.ROOT / 'docs' / name).parent
            for src in re.findall(r'<img [^>]*src="([^"]+)"', text):
                self.assertTrue((folder / src).is_file(), (name, src))
            for link in re.findall(r'href="((?!http|#)[^"#]+\.html)', text):
                self.assertIn(str((folder / link).resolve().relative_to(br.ROOT / 'docs')),
                              set(self.pages) | {'index.html'}, (name, link))

    def test_the_credits_page_carries_every_custodians_wording(self):
        # the stories link here instead of listing credits themselves, so nothing may be missing
        page = self.pages['credits.html']
        for c in br.credits.CREDITS.values():
            self.assertIn(br.e(c['text']), page)
            self.assertIn(br.e(c['modified']), page)
            self.assertIn(c['link'], page)

    def test_evidence_links_a_register_baptism_to_its_civil_birth_and_shows_what_differs(self):
        page = next(t for n, t in self.pages.items() if 'id="TAW-B-p017-r215"' in t)
        card = page.split('id="TAW-B-p017-r215"')[1].split('</article>')[0]
        self.assertIn('civil-births.html#CIV-B-donegal-1875-304', card)
        self.assertIn('DIFFERS on father surname: Meelly here, Kelly there', card)

    def test_every_record_has_an_evidence_panel_and_evidence_links_resolve(self):
        ids = {}
        for name, text in self.pages.items():
            for i in re.findall(r'<article class="rec" id="([^"]+)"', text):
                ids[i] = name.split('/')[1].rsplit('-', 1)[0]
        for name, text in self.pages.items():
            if name.startswith('review/'):
                self.assertEqual(text.count('<article class="rec"'), text.count('<section class="ev">'), name)
            for slug, i in re.findall(r'href="([a-z-]+)\.html#([^"]+)"', text):
                if name.startswith('review/') and slug in ids.values():
                    self.assertEqual(ids.get(i), slug, (name, i))

    def test_names_are_matched_through_variants_and_latin_forms(self):
        names = ev.Names()
        self.assertEqual(names.given('Joannes'), names.given('John'))
        self.assertEqual(names.surname('MacGinty'), names.surname('McGinty'))
        self.assertEqual(ev.split_name('Margaret Jane Thompson formerly Freeburn'), ('Margaret', 'Thompson', 'Freeburn'))


if __name__ == '__main__':
    unittest.main()
