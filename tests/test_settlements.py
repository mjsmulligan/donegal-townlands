"""Towns and streets in the place layer: fetch naming, place rows, parish filter, matcher and alias check.

The Logainm responses below are SYNTHETIC, like those in test_logainm.py: invented IDs, and field names as
tools/logainm.py reads them. The real shape of a town's street list (category code SR) must be confirmed against a
live snapshot before places.csv is rebuilt with towns in it.
"""
import csv
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import logainm  # noqa: E402
import place_match as pm  # noqa: E402

DATE = "2026-01-01"
COUNTY = {"id": 900100, "nameEN": "Test County", "category": {"id": "CON", "nameEN": "County"}}
DED_REF = {"id": 900001, "nameEN": "Testded", "category": {"id": "ED", "nameEN": "Electoral Division"}}

DED = {"id": 900001, "nameEN": "Testded", "categories": [{"id": "ED", "nameEN": "Electoral Division"}],
       "includedIn": [COUNTY]}
TOWN = {"id": 900010, "nameEN": "Testtown", "categories": [{"id": "TN", "nameEN": "Town"}],
        "geography": {"coordinates": [{"latitude": "54.6", "longitude": "-8.1"}]},
        "includedIn": [COUNTY, DED_REF,
                       {"id": 900201, "nameEN": "Barony A", "category": {"id": "BAR", "nameEN": "Barony"}},
                       {"id": 900202, "nameEN": "Barony B", "category": {"id": "BAR", "nameEN": "Barony"}}]}
VILLAGE = dict(TOWN, id=900020, nameEN="Testvillage", categories=[{"id": "VL", "nameEN": "Village"}])
# A street's category name is not known until a live snapshot is read, so the second one is deliberately odd.
STREET_1 = {"id": 900011, "nameEN": "Main Street", "categories": [{"id": "SR", "nameEN": "Street"}],
            "includedIn": [COUNTY, DED_REF]}
STREET_2 = {"id": 900012, "nameEN": "The Diamond", "categories": [{"id": "SR", "nameEN": "Square"}],
            "includedIn": [COUNTY]}
OTHER_TOWN_STREET = {"id": 900021, "nameEN": "Main Street", "categories": [{"id": "SR", "nameEN": "Street"}],
                     "includedIn": [COUNTY]}
TOWNLAND = {"id": 900002, "nameEN": "Testland", "categories": [{"id": "BF", "nameEN": "Townland"}],
            "includedIn": [COUNTY, {"id": 900300, "nameEN": "Test Parish", "category": {"id": "PAR", "nameEN": "Civil Parish"}}]}


def write_snapshot(base, files):
    """files: [(name, kind, logainm_id, data)]"""
    raw = base / DATE / "raw"
    raw.mkdir(parents=True)
    rows = []
    for name, kind, lid, data in files:
        content = json.dumps(data).encode()
        (raw / name).write_bytes(content)
        rows.append({"file": f"raw/{name}", "kind": kind, "logainm_id": lid, "query": "test",
                     "retrieved_at": "2026-01-01T00:00:00Z", "sha256": logainm.sha256_bytes(content),
                     "licence_note": logainm.LICENCE_NOTE})
    logainm.write_manifest(DATE, rows)


class SettlementRows(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.original = logainm.SNAPSHOT_ROOT
        logainm.SNAPSHOT_ROOT = pathlib.Path(self.tmp.name)
        self.addCleanup(setattr, logainm, "SNAPSHOT_ROOT", self.original)
        write_snapshot(logainm.SNAPSHOT_ROOT, [
            ("place_900001.json", "place", 900001, DED),
            ("children_900001_p1.json", "children", 900001, {"count": 1, "results": [{"id": 900002}]}),
            ("place_900002.json", "place", 900002, TOWNLAND),
            ("place_900010.json", "place", 900010, TOWN),
            ("children_900010_SR_p1.json", "children", 900010, {"count": 2, "results": [{"id": 900011}, {"id": 900012}]}),
            ("place_900011.json", "place", 900011, STREET_1),
            ("place_900012.json", "place", 900012, STREET_2),
        ])
        self.rows = {r["logainm_id"]: r for r in logainm.build_rows(DATE)}

    def test_a_town_is_a_town_with_its_ded(self):
        town = self.rows[900010]
        self.assertEqual((town["place_type"], town["ded_id"], town["parent_id"]), ("town", 900001, ""))

    def test_a_village_is_also_a_town(self):
        self.assertEqual(logainm.place_row(VILLAGE, 900020, DATE)["place_type"], "town")

    def test_every_child_of_a_town_is_a_street_that_names_its_town(self):
        for lid in (900011, 900012):
            self.assertEqual((self.rows[lid]["place_type"], self.rows[lid]["parent_id"]), ("street", 900010))

    def test_townlands_and_deds_have_no_parent_id(self):
        self.assertEqual(self.rows[900002]["parent_id"], "")
        self.assertEqual(self.rows[900001]["parent_id"], "")
        self.assertEqual(self.rows[900002]["place_type"], "townland")
        self.assertEqual(self.rows[900002]["ded_id"], 900001)

    def test_the_place_table_has_the_parent_column_and_is_deterministic(self):
        out = pathlib.Path(self.tmp.name) / "places.csv"
        logainm.write_places(logainm.build_rows(DATE), out)
        first = out.read_bytes()
        logainm.write_places(logainm.build_rows(DATE), out)
        self.assertEqual(first, out.read_bytes())
        with out.open(encoding="utf-8", newline="") as h:
            self.assertEqual(csv.DictReader(h).fieldnames[-1], "parent_id")

    def test_the_townland_children_file_keeps_its_old_name(self):
        self.assertEqual(logainm.children_file(900001, "BF", 1), "children_900001_p1.json")
        self.assertEqual(logainm.children_file(900010, "SR", 2), "children_900010_SR_p2.json")

    def test_parish_filter_keeps_a_town_in_a_kept_ded_with_its_streets(self):
        rows = list(self.rows.values())
        other_town = logainm.place_row(dict(TOWN, id=900030, nameEN="Elsewhere",
                                            includedIn=[COUNTY, dict(DED_REF, id=900099)]), 900030, DATE)
        other_street = logainm.place_row(OTHER_TOWN_STREET, 900031, DATE, 900030, "town")
        kept = logainm.filter_parish(rows + [other_town, other_street], 900300)
        self.assertEqual([r["logainm_id"] for r in kept], [900001, 900002, 900010, 900011, 900012])

    def test_a_town_with_no_ded_row_and_a_street_with_no_town_row_are_reported(self):
        rows = list(self.rows.values())
        self.assertEqual(logainm.missing_parents(rows), [])
        self.assertEqual(logainm.missing_towns(rows), [])
        self.assertEqual(logainm.missing_parents([r for r in rows if r["place_type"] != "ded"]), ["900001"])
        self.assertEqual(logainm.missing_towns([r for r in rows if r["place_type"] != "town"]), ["900010"])


class SettlementMatching(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {"logainm_id": "10", "name_en": "Testtown", "place_type": "town", "parent_id": ""},
            {"logainm_id": "11", "name_en": "Main Street", "place_type": "street", "parent_id": "10"},
            {"logainm_id": "12", "name_en": "Quay Street", "place_type": "street", "parent_id": "10"},
            {"logainm_id": "20", "name_en": "Othertown", "place_type": "town", "parent_id": ""},
            {"logainm_id": "21", "name_en": "Main Street", "place_type": "street", "parent_id": "20"},
            {"logainm_id": "30", "name_en": "Straness", "place_type": "townland", "parent_id": ""},
            {"logainm_id": "40", "name_en": "Testded", "place_type": "ded", "parent_id": ""},
        ]

    def test_townlands_are_unchanged_by_the_new_types(self):
        self.assertEqual(pm.townlands(rows=self.rows), {"straness": [("30", "Straness")]})

    def test_a_street_name_is_ambiguous_until_it_is_scoped_to_its_town(self):
        held = pm.by_name(("street",), rows=self.rows)
        self.assertEqual(pm.resolve("Main Street", held, {})[2], "ambiguous")
        scope = pm.street_ids("10", rows=self.rows)
        self.assertEqual(scope, {"11", "12"})
        self.assertEqual(pm.resolve("main street", held, {}, scope=scope), ("11", "Main Street", "exact"))
        self.assertEqual(pm.resolve("Church Street", held, {}, scope=scope)[2], "unmatched")

    def check_rows(self, rows):
        with tempfile.TemporaryDirectory() as tmp:
            places = pathlib.Path(tmp) / "places.csv"
            with places.open("w", encoding="utf-8", newline="") as h:
                w = csv.DictWriter(h, ["logainm_id", "name_en", "place_type", "parent_id"])
                w.writeheader()
                w.writerows(self.rows)
            path = pathlib.Path(tmp) / "a.csv"
            with path.open("w", encoding="utf-8", newline="") as h:
                w = csv.DictWriter(h, pm.FIELDS, restval="")
                w.writeheader()
                for r in rows:
                    w.writerow(dict(authority="user", basis="x", **r))
            return pm.check(path, places)

    def test_an_alias_may_stand_for_a_street_or_a_town(self):
        self.assertEqual(self.check_rows([{"alias": "The Key", "logainm_id": "12", "townland": "Quay Street"}]), [])
        self.assertEqual(self.check_rows([{"alias": "Testtn", "logainm_id": "10", "townland": "Testtown"}]), [])

    def test_an_alias_may_not_stand_for_a_ded(self):
        msgs = self.check_rows([{"alias": "Tested", "logainm_id": "40", "townland": "Testded"}])
        self.assertEqual(len(msgs), 1)
        self.assertIn("is a ded, not a townland", msgs[0])


if __name__ == "__main__":
    unittest.main()


def test_settlement_is_on_the_map_index():
    """Donegal Town appears as its own card tagged Town, as a point, and the townland Donegal is untouched."""
    import json
    import re
    from tools import build
    entries = {e['slug']: e for e in build.index_entries()}
    town = entries['donegal-town']
    assert town['name'] == 'Donegal Town' and town['settlement'] and town['outline'] is None
    assert town['lat'] and town['lng'] and town['doc']
    assert all(k != 'Parish register' for k, _ in town['summary'])
    assert entries['donegal']['name'] == 'Donegal' and not entries['donegal'].get('settlement')
    page = (build.ROOT / 'docs' / 'index.html').read_text(encoding='utf-8')
    assert re.search(r'data-slug="donegal-town".*?<span class="card-tag">Town</span>', page, re.S)
    assert '"slug": "donegal-town"' in page


def test_town_point_is_the_middle_of_its_streets_and_drawn_on_top():
    """The map point is the median of the streets' points, not Logainm's town point, which is at the edge of Donegal."""
    from tools import build
    town = {e['slug']: e for e in build.index_entries()}['donegal-town']
    assert abs(float(town['lat']) - 54.6548) < 0.001 and abs(float(town['lng']) + 8.1091) < 0.001
    page = (build.ROOT / 'docs' / 'index.html').read_text(encoding='utf-8')
    assert '"settlement": true' in page and 'towns.forEach' in page


def test_settlement_story_is_built_from_its_census_and_town_baptisms():
    """The Donegal Town story exists, counts households within each street (house numbers repeat from street to
    street) and carries the 56 baptisms filed under the town; the card links to it."""
    import json
    from tools import build
    doc = json.loads((build.ROOT / 'settlements' / 'donegal-town' / 'records' / 'story.json').read_text(encoding='utf-8'))
    beats = [b for c in doc['chapters'] for b in c['beats']]
    assert sum(1 for b in beats if b['kind'] == 'baptism') == 56
    census = next(b for b in beats if b['kind'] == 'census')
    assert '232' in census['caption'] and '246' in census['caption']
    assert (build.ROOT / 'docs' / 'data' / 'donegal-town.js').is_file()
    page = (build.ROOT / 'docs' / 'index.html').read_text(encoding='utf-8')
    assert 'Zoom to town' in page


def test_read_census_makes_household_numbers_unique_across_streets():
    from tools import events
    import pathlib, tempfile, json
    with tempfile.TemporaryDirectory() as d:
        base = pathlib.Path(d)
        (base / 'records').mkdir()
        (base / 'records' / 'census.json').write_text(json.dumps({'1901': [
            {'h': 1, 'st': 'Main Street'}, {'h': 1, 'st': 'Main Street'}, {'h': 1, 'st': 'Quay Street'}]}))
        assert [p['h'] for p in events.read_census(base)['1901']] == [1, 1, 2]
        (base / 'records' / 'census.json').write_text(json.dumps({'1901': [{'h': 1}, {'h': 1}, {'h': 2}]}))
        assert [p['h'] for p in events.read_census(base)['1901']] == [1, 1, 2]     # a townland's own numbers are left alone
