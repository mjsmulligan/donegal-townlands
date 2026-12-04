"""DED outlines made by dissolving the townland outlines (tools/build_ded_boundaries.py)."""
import collections
import csv
import json
import unittest
from tools import build_ded_boundaries as bd, build


def square(x, y, s=1.0):
    return [[[x, y], [x + s, y], [x + s, y + s], [x, y + s], [x, y]]]


def area(ring):
    return abs(bd.ring_area(ring))


class DissolveTests(unittest.TestCase):
    def test_two_neighbours_merge_into_one_ring(self):
        merged = bd.dissolve([square(0, 0), square(1, 0)])
        self.assertEqual(len(merged), 1)
        self.assertEqual(len(merged[0]), 1)
        self.assertAlmostEqual(area(merged[0][0]), 2.0)

    def test_a_ring_of_neighbours_leaves_a_hole(self):
        tiles = [square(x, y) for x in range(3) for y in range(3) if (x, y) != (1, 1)]
        merged = bd.dissolve(tiles)
        self.assertEqual(len(merged), 1)
        self.assertEqual(len(merged[0]), 2)                       # outer ring and one hole
        self.assertAlmostEqual(area(merged[0][0]), 9.0)
        self.assertAlmostEqual(area(merged[0][1]), 1.0)

    def test_separate_shapes_stay_separate(self):
        merged = bd.dissolve([square(0, 0), square(5, 5)])
        self.assertEqual(len(merged), 2)

    def test_outer_rings_run_counter_clockwise(self):
        merged = bd.dissolve([square(0, 0), square(1, 0)])
        self.assertGreater(bd.ring_area(merged[0][0]), 0)

    def test_the_same_input_gives_the_same_output(self):
        a = bd.dissolve([square(0, 0), square(1, 0), square(2, 0)])
        b = bd.dissolve([square(2, 0), square(0, 0), square(1, 0)])
        self.assertEqual(a, b)


class CommittedFileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.geo = json.loads(bd.Path(build.DED_FILE).read_text(encoding='utf-8'))

    def test_every_ded_in_the_register_with_townlands_has_a_shape_name_and_count(self):
        """Expected values come from the place register and the outline file, so a new DED needs no edit here."""
        with (build.ROOT / 'data/processed/places/places.csv').open(encoding='utf-8-sig', newline='') as h:
            rows = list(csv.DictReader(h))
        towns = [r for r in rows if r['place_type'] == 'townland']
        names = {r['logainm_id']: r['name_en'] for r in rows if r['place_type'] == 'ded'}
        count = collections.Counter(r['ded_id'] for r in towns)
        outlined = build.load_outlines()
        have = collections.Counter(r['ded_id'] for r in towns if r['logainm_id'] in outlined)
        shapes = {str(f['properties']['ded_id']): f['properties'] for f in self.geo['features']}
        self.assertEqual(len(shapes), len(self.geo['features']))          # no DED twice
        self.assertEqual(set(shapes), set(have))
        for ded, p in shapes.items():
            self.assertTrue(p['name_en'])
            self.assertEqual(p['name_en'], names[ded])
            self.assertEqual(p['townlands'], count[ded])
            self.assertEqual(p['with_outline'], have[ded])
            self.assertGreater(p['townlands'], 0)

    def test_the_published_index_carries_the_current_ded_outlines(self):
        page = (build.ROOT / 'docs' / 'index.html').read_text(encoding='utf-8')
        data = json.JSONDecoder().raw_decode(page[page.index('var data=') + len('var data='):])[0]
        self.assertEqual(data['deds'], build.load_ded_outlines(), 'stale map: run python tools/build.py')

    def test_every_ded_is_one_closed_ring_and_credits_tailte(self):
        for f in self.geo['features']:
            self.assertEqual(f['geometry']['type'], 'Polygon')
            ring = f['geometry']['coordinates'][0]
            self.assertEqual(ring[0], ring[-1])
        self.assertIn('Tailte', self.geo['attribution'])

    def test_loader_gives_the_index_what_it_needs(self):
        deds = build.load_ded_outlines()
        self.assertEqual(len(deds), len(self.geo['features']))
        for d, f in zip(deds, self.geo['features']):
            p = d['properties']
            self.assertEqual(sorted(p), ['ded_id', 'label', 'name', 'name_ga', 'townlands'])
            self.assertEqual((p['ded_id'], p['name']), (f['properties']['ded_id'], f['properties']['name_en']))
            self.assertTrue(p['name'])
            self.assertGreater(p['townlands'], 0)
            self.assertEqual(d['geometry'], f['geometry'])

    def test_every_ded_has_a_label_point_inside_its_own_shape(self):
        labels = build.load_ded_labels()
        with build.DED_LABEL_FILE.open(encoding='utf-8-sig', newline='') as h:
            rows = {r['ded_id']: r['name_en'] for r in csv.DictReader(h)}
        for f in self.geo['features']:
            ded, name = str(f['properties']['ded_id']), f['properties']['name_en']
            self.assertIn(ded, labels, 'no label position for ' + name)
            self.assertEqual(rows[ded], name)
            lat, lng = labels[ded]
            self.assertTrue(inside(lng, lat, f['geometry']['coordinates'][0]), name + ' label is outside its DED')


def inside(x, y, ring):
    hit = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


if __name__ == '__main__':
    unittest.main()
