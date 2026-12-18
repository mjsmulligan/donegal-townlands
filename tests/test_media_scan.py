"""Tests for tools/media_scan.py and the source collections in tools/media.py. Run from the repo root:

    python -m pytest -q tests/test_media_scan.py

Every test works in a temporary directory. The real repository is never touched.
"""
import json
import tempfile
import unittest
from pathlib import Path

from tests.test_media import jpeg
from tools import media, media_scan

PROFILE = {
    'scope': 'griffiths',
    'source': "Griffith's Valuation, original page image",
    'filename': r'^griffiths-(?P<parish>[a-z-]+)-p(?P<page>\d+)(?:-(?P<townlands>[a-z0-9-]+(?:\+[a-z0-9-]+)*))?\.jpg$',
    'caption': "Griffith's Valuation, Parish of {Parish}, page {page_number}",
    'alt': 'A printed page, Parish of {Parish}, page {page_number}',
    'reference': 'Griffith\'s Valuation, {Parish}, p. {page_number}',
}


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for slug in ('cullionboy', 'ballydevitt'):
            (self.root / 'townlands' / slug).mkdir(parents=True)
        self.folder = self.root / 'docs' / 'media' / 'sources' / 'griffiths'
        self.folder.mkdir(parents=True)
        (self.folder / 'source.json').write_text(json.dumps(PROFILE), encoding='utf-8')

    def image(self, name):
        (self.folder / name).write_bytes(jpeg(100, 200))

    def sheet(self):
        return (self.folder / 'media.csv').read_text(encoding='utf-8')


class ScanTests(Base):
    def test_a_new_image_gets_a_row_from_its_folder_and_name(self):
        self.image('griffiths-donegal-p095-cullionboy.jpg')
        added, problems, _ = media_scan.scan(self.root)
        self.assertEqual(problems, [])
        row = added[0][1]
        self.assertEqual(row['caption'], "Griffith's Valuation, Parish of Donegal, page 95")
        self.assertEqual(row['townlands'], 'cullionboy')
        self.assertIn('Donegal, p. 95', row['reference'])
        self.assertIn('griffiths-donegal-p095-cullionboy.jpg', self.sheet())

    def test_several_townlands_share_one_row(self):
        self.image('griffiths-donegal-p096-ballydevitt+cullionboy.jpg')
        added, _, _ = media_scan.scan(self.root)
        self.assertEqual(added[0][1]['townlands'], 'ballydevitt;cullionboy')

    def test_a_second_scan_adds_nothing_and_keeps_existing_rows(self):
        self.image('griffiths-donegal-p095-cullionboy.jpg')
        media_scan.scan(self.root)
        first = self.sheet()
        self.assertEqual(media_scan.scan(self.root)[0], [])
        self.assertEqual(self.sheet(), first)
        self.image('griffiths-donegal-p096-cullionboy.jpg')
        media_scan.scan(self.root)
        self.assertTrue(self.sheet().startswith(first))

    def test_an_unmatched_name_or_unknown_townland_is_reported_not_guessed(self):
        self.image('scan-me.jpg')
        self.image('griffiths-donegal-p097-nowhere.jpg')
        self.image('griffiths-donegal-p098.jpg')
        added, problems, _ = media_scan.scan(self.root)
        self.assertEqual(added, [])
        reasons = {f: r for _, f, r in problems}
        self.assertIn('does not fit', reasons['scan-me.jpg'])
        self.assertIn('unknown townland nowhere', reasons['griffiths-donegal-p097-nowhere.jpg'])
        self.assertIn('names no townland', reasons['griffiths-donegal-p098.jpg'])
        self.assertFalse((self.folder / 'media.csv').exists())

    def test_dry_run_writes_nothing_and_images_are_never_touched(self):
        self.image('griffiths-donegal-p095-cullionboy.jpg')
        before = (self.folder / 'griffiths-donegal-p095-cullionboy.jpg').read_bytes()
        added, _, _ = media_scan.scan(self.root, dry_run=True)
        self.assertEqual(len(added), 1)
        self.assertFalse((self.folder / 'media.csv').exists())
        media_scan.scan(self.root)
        self.assertEqual((self.folder / 'griffiths-donegal-p095-cullionboy.jpg').read_bytes(), before)

    def test_a_collection_without_a_pattern_is_skipped(self):
        census = self.root / 'docs' / 'media' / 'sources' / 'census-1926'
        census.mkdir()
        (census / 'source.json').write_text(json.dumps({'scope': 'census', 'source': 'NAI', 'credit': 'nai1926'}), encoding='utf-8')
        (census / 'a.jpg').write_bytes(jpeg(10, 10))
        added, problems, skipped = media_scan.scan(self.root)
        self.assertEqual((added, problems, skipped), ([], [], ['census-1926']))


class CollectionRowsTests(Base):
    def setUp(self):
        super().setUp()
        (self.root / 'townlands' / 'cullionboy' / 'media').mkdir()

    def test_a_townland_picks_up_the_collection_rows_that_name_it(self):
        self.image('griffiths-donegal-p096-ballydevitt+cullionboy.jpg')
        self.image('griffiths-donegal-p097-ballydevitt.jpg')
        media_scan.scan(self.root)
        res = media.load_case(self.root / 'townlands' / 'cullionboy')
        self.assertEqual(res['errors'], [])
        self.assertEqual([r['file'] for r in res['rows']], ['sources/griffiths/griffiths-donegal-p096-ballydevitt+cullionboy.jpg'])
        row = res['rows'][0]
        self.assertEqual((row['scope'], row['source']), ('griffiths', PROFILE['source']))

    def test_rows_take_the_credit_and_year_from_source_json(self):
        census = self.root / 'docs' / 'media' / 'sources' / 'census-1926'
        census.mkdir()
        (census / 'source.json').write_text(json.dumps(
            {'scope': 'census', 'source': 'NAI', 'credit': 'nai1926', 'year': '1926'}), encoding='utf-8')
        (census / 'f.jpg').write_bytes(jpeg(10, 10))
        (census / 'media.csv').write_text('file,caption,alt,reference,date,year,focus,townlands\n'
                                          'f.jpg,Form,,REF,1926,,,cullionboy\n', encoding='utf-8')
        res = media.load_case(self.root / 'townlands' / 'cullionboy')
        self.assertEqual(res['errors'], [])
        self.assertEqual((res['rows'][0]['credit'], res['rows'][0]['year'], res['rows'][0]['scope']), ('nai1926', '1926', 'census'))
        self.assertEqual(media.describe(res['rows'], self.root / 'townlands' / 'cullionboy')['header'], [])

    def test_check_repo_reports_collection_problems(self):
        self.image('griffiths-donegal-p095-cullionboy.jpg')
        self.image('loose.jpg')
        (self.folder / 'media.csv').write_text(
            'file,caption,alt,reference,date,townlands\n'
            'griffiths-donegal-p095-cullionboy.jpg,Cap,,,,cullionboy\n'
            'missing.jpg,Cap,,,,cullionboy\n'
            'griffiths-donegal-p095-cullionboy.jpg,Cap,,,,nowhere\n', encoding='utf-8')
        errors, warnings, _ = media.check_repo(self.root)
        text = '\n'.join(errors)
        self.assertIn('file not found in docs/media/sources/griffiths/: missing.jpg', text)
        self.assertIn('unknown townland nowhere', text)
        self.assertIn('file is listed twice', text)
        self.assertTrue(any('loose.jpg has no row' in w for w in warnings))

    def test_a_bad_profile_is_an_error(self):
        (self.folder / 'source.json').write_text(json.dumps({'scope': 'nope'}), encoding='utf-8')
        errors, _, _ = media.check_repo(self.root)
        self.assertTrue(any('scope must be one of' in e for e in errors))
        self.assertTrue(any('source is required' in e for e in errors))


if __name__ == '__main__':
    unittest.main()
