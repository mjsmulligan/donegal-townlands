"""Tests for tools/parishes.py, the civil and Catholic parish layers of the map index.

The places, cases and outlines are invented: unit squares side by side, so the merged shapes and label
points can be checked by hand. The committed files are checked by tools/data_checks.py (run by validate.py).
"""
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import parishes  # noqa: E402

PLACE_HEAD = "logainm_id,name_en,name_ga,place_type,ded_id,civil_parish_id,barony_id,county_id,latitude,longitude,snapshot_date\n"


def square(x, y):
    return {"type": "Polygon", "coordinates": [[[x, y], [x + 1, y], [x + 1, y + 1], [x, y + 1], [x, y]]]}


class ParishLayerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = pathlib.Path(self.tmp.name)
        places = root / "data" / "processed" / "places"
        places.mkdir(parents=True)
        (places / "places.csv").write_text(
            PLACE_HEAD
            + "10,Dedone,,ded,,,,1,,,\n"
            + "1,Alpha,,townland,10,784,52,1,,,\n"
            + "2,Beta,,townland,10,784,52,1,,,\n"
            + "3,Gamma,,townland,11,785,52,1,,,\n"
            + "4,Delta,,townland,10,999,52,1,,,\n",
            encoding="utf-8")
        (places / "townland_cases.csv").write_text(
            "logainm_id,case_path\n1,townlands/alpha\n2,townlands/beta\n3,townlands/gamma\n4,townlands/delta\n",
            encoding="utf-8")
        ref = root / "data" / "reference"
        ref.mkdir(parents=True)
        (ref / "civil_parishes.csv").write_text(
            "civil_parish_id,name_en,townlands_listed,source,checked_date\n"
            "784,Donegal,73,x,2026-12-05\n785,Drumhome,106,x,2026-12-05\n", encoding="utf-8")
        baptisms = root / "baptisms.csv"
        baptisms.write_text("townland,townland_status,logainm_id\nAlpha,verified,1\nAlpha,dictionary,1\nAlpha,unresolved,1\nBeta,proposed,2\n",
                            encoding="utf-8")
        self.saved = parishes.ROOT, parishes.PLACES, parishes.BAPTISMS
        parishes.ROOT, parishes.PLACES, parishes.BAPTISMS = root, places, baptisms

    def tearDown(self):
        parishes.ROOT, parishes.PLACES, parishes.BAPTISMS = self.saved
        self.tmp.cleanup()

    def entries(self, with_outline=("alpha", "beta", "gamma", "delta")):
        pos = {"alpha": (0, 0), "beta": (1, 0), "gamma": (5, 5), "delta": (9, 9)}
        return [{"slug": s, "outline": square(*pos[s]) if s in with_outline else None}
                for s in ("alpha", "beta", "gamma", "delta")]

    def test_townland_panel_values(self):
        out = parishes.load(self.entries())
        self.assertEqual(out["townlands"]["alpha"],
                         {"civil": "Donegal", "ded": "Dedone", "catholic": "Tawnawilly", "baptisms": 2})
        self.assertEqual(out["townlands"]["gamma"]["catholic"], "Drumhome")
        # Gamma's DED has no row in places.csv (the 2026-12-07 Drumhome gap): the panel shows it blank.
        self.assertEqual(out["townlands"]["gamma"]["ded"], "")
        # A parish missing from the reference list gets no civil or Catholic parish.
        self.assertEqual(out["townlands"]["delta"]["civil"], "")
        self.assertEqual(out["townlands"]["delta"]["catholic"], "")

    def test_neighbouring_townlands_merge_into_one_parish_shape(self):
        out = parishes.load(self.entries())
        donegal = [f for f in out["civil"] if f["properties"]["name"] == "Donegal"][0]
        self.assertEqual(donegal["properties"]["count"], "2 of 73 townlands")
        self.assertEqual(len(donegal["geometry"]["coordinates"]), 1)          # one polygon
        self.assertEqual(len(donegal["geometry"]["coordinates"][0]), 1)       # no hole
        lat, lng = donegal["properties"]["label"]
        self.assertAlmostEqual(lat, 0.5)
        self.assertAlmostEqual(lng, 1.0)

    def test_catholic_layer_follows_the_civil_parish(self):
        out = parishes.load(self.entries())
        names = {f["properties"]["name"]: f["properties"]["count"] for f in out["catholic"]}
        self.assertEqual(names, {"Tawnawilly": "2 townlands", "Drumhome": "1 townlands"})

    def test_a_parish_with_no_outlines_has_no_shape_but_its_townlands_keep_their_panel(self):
        out = parishes.load(self.entries(with_outline=("alpha", "beta")))
        self.assertEqual([f["properties"]["name"] for f in out["civil"]], ["Donegal"])
        self.assertEqual([f["properties"]["name"] for f in out["catholic"]], ["Tawnawilly"])
        self.assertEqual(out["townlands"]["gamma"]["civil"], "Drumhome")

    def test_only_cases_shown_on_the_index_are_counted(self):
        out = parishes.load([e for e in self.entries() if e["slug"] != "beta"])
        self.assertNotIn("beta", out["townlands"])
        donegal = [f for f in out["civil"] if f["properties"]["name"] == "Donegal"][0]
        self.assertEqual(donegal["properties"]["count"], "1 of 73 townlands")


if __name__ == "__main__":
    unittest.main()
