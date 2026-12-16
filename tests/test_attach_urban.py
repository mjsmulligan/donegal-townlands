"""Attaching a town's census rows to its settlement record, on synthetic returns and on the committed Donegal ones."""
import csv
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import attach_census as ac  # noqa: E402
import attach_urban as au  # noqa: E402
import place_match  # noqa: E402

PLACE_FIELDS = ["logainm_id", "name_en", "name_ga", "place_type", "ded_id", "civil_parish_id", "barony_id",
                "county_id", "latitude", "longitude", "snapshot_date", "parent_id"]
CENSUS_FIELDS = ["id", "census_year", "county", "surname", "firstname", "townland", "ded", "age", "sex",
                 "house_number", "relation_to_head", "marriage_status", "occupation_updated",
                 "relation_to_head_updated", "language_updated", "images"]


def place(lid, name, kind, ded="", parent=""):
    return dict.fromkeys(PLACE_FIELDS, "") | {"logainm_id": lid, "name_en": name, "place_type": kind,
                                               "ded_id": ded, "parent_id": parent, "latitude": "54.6",
                                               "longitude": "-8.1", "snapshot_date": "2026-01-01"}


PLACES = [
    place("900", "Testded", "ded"),
    place("1", "Straness", "townland", ded="900"),
    place("10", "Testtown", "town", ded="900"),
    place("11", "Main Street", "street", parent="10"),
    place("12", "Tirchonaill Street", "street", parent="10"),
    place("13", "The Diamond", "street", parent="10"),
    place("14", "The Glebe", "street", parent="10"),
    place("2", "Glebe", "townland", ded="900"),
]
ROWS_1901 = [("Main Street", "Ann"), ("Main Street", "Bob"), ("Diamond", "Cy"), ("Bridge End", "Di"),
             ("Straness", "Ed"), ("Edrim Glebe", "Flo"), ("The Glebe", "Gus")]
ROWS_1911 = [("Testtown: Main Street (part of)", "Ann"), ("Testtown: Tyrconnell St. (part of)", "Bob"),
             ("Testtown: Bridge End (part of)", "Cy"), ("Straness", "Di")]


def write_csv(path, fields, rows):
    with pathlib.Path(path).open("w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


class AttachUrban(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = pathlib.Path(self.tmp.name)
        (self.root / "census").mkdir()
        self.original = ac.CENSUS_DIR
        ac.CENSUS_DIR = self.root / "census"
        self.addCleanup(setattr, ac, "CENSUS_DIR", self.original)
        self.places = self.root / "places.csv"
        write_csv(self.places, PLACE_FIELDS, PLACES)
        self.ref = self.root / "urban_labels.csv"
        write_csv(self.ref, au.FIELDS, [])
        for year, rows in ((1901, ROWS_1901), (1911, ROWS_1911)):
            write_csv(ac.CENSUS_DIR / f"Testded_{year}.csv", CENSUS_FIELDS, [
                dict.fromkeys(CENSUS_FIELDS, "") | {"id": str(i), "census_year": str(year), "townland": label,
                                                    "firstname": first, "surname": "Smith", "age": "30", "sex": "F",
                                                    "house_number": "1", "images": "[]"}
                for i, (label, first) in enumerate(rows)])

    def run_attach(self):
        return au.attach("Testded", 10, places_path=self.places, reference_path=self.ref, out=self.root / "out")

    def load(self, name):
        return json.loads((self.root / "out" / "testtown-town" / "records" / name).read_text(encoding="utf-8"))

    def test_the_rows_that_attach_and_the_way_each_was_placed(self):
        lines, ok = self.run_attach()
        self.assertTrue(ok, lines)
        census, match = self.load("census.json"), self.load("census_match.json")
        self.assertEqual({y: len(v) for y, v in census.items()}, {"1901": 2, "1911": 3})
        methods = {y: {s["spelling"]: s["method"] for s in v["spellings"]} for y, v in match["years"].items()}
        self.assertEqual(methods["1901"], {"Main Street": "exact_street_name"})
        self.assertEqual(set(methods["1911"].values()), {"return_names_town"})
        self.assertEqual(match["status"], "proposed")

    def test_a_townland_never_attaches(self):
        self.run_attach()
        written = {r["st"] for rows in self.load("census.json").values() for r in rows}
        self.assertNotIn("Straness", written)
        self.assertNotIn("Edrim Glebe", written)

    def test_the_written_label_is_kept_on_every_row_and_the_street_is_set_only_on_an_exact_name(self):
        self.run_attach()
        census = self.load("census.json")
        self.assertEqual({(r["st"], r["sid"]) for r in census["1901"]}, {("Main Street", "11")})
        self.assertEqual({(r["st"], r["sid"]) for r in census["1911"]},
                         {("Testtown: Main Street (part of)", "11"),
                          ("Testtown: Tyrconnell St. (part of)", ""),   # the town is named; the street is not agreed
                          ("Testtown: Bridge End (part of)", "")})

    def test_a_row_is_the_townland_row_plus_st_and_sid(self):
        self.run_attach()
        row = self.load("census.json")["1901"][0]
        self.assertEqual(set(row), set(ac.build_row(1901, {})) | {"st", "sid"})

    def test_a_variant_and_an_unknown_street_stay_out_and_visible(self):
        self.run_attach()
        left = {r["spelling"]: r for r in self.load("census_match.json")["unattached"]["1901"]}
        self.assertEqual(left["Diamond"]["similar_streets_not_confirmed"], "The Diamond")
        self.assertEqual(left["Diamond"]["rows"], 1)
        self.assertIn("Bridge End", left)
        self.assertNotIn("Straness", left)   # a townland is not an urban label

    def test_a_street_name_that_is_also_a_townland_is_held_for_the_user(self):
        self.run_attach()
        left = {r["spelling"]: r for r in self.load("census_match.json")["unattached"]["1901"]}
        self.assertIn("also a townland", left["The Glebe"]["note"])
        written = {r["st"] for r in self.load("census.json")["1901"]}
        self.assertNotIn("The Glebe", written)

    def test_the_user_can_settle_it_with_a_reference_row(self):
        write_csv(self.ref, au.FIELDS, [
            {"label": "The Glebe", "census_year": "1901", "town_logainm_id": "10", "street_logainm_id": "14",
             "authority": "user", "basis": "x"}])
        self.run_attach()
        self.assertIn(("The Glebe", "14"), {(r["st"], r["sid"]) for r in self.load("census.json")["1901"]})

    def test_an_agreed_reference_row_attaches_a_variant_with_its_street(self):
        write_csv(self.ref, au.FIELDS, [
            {"label": "Diamond", "census_year": "1901", "town_logainm_id": "10", "street_logainm_id": "13",
             "authority": "user", "basis": "x"},
            {"label": "Bridge End", "census_year": "", "town_logainm_id": "10", "street_logainm_id": "",
             "authority": "user", "basis": "x"}])
        self.run_attach()
        census = self.load("census.json")
        self.assertEqual({(r["st"], r["sid"]) for r in census["1901"]},
                         {("Main Street", "11"), ("Diamond", "13"), ("Bridge End", "")})
        methods = {s["spelling"]: s["method"] for s in self.load("census_match.json")["years"]["1901"]["spellings"]}
        self.assertEqual((methods["Diamond"], methods["Bridge End"]), ("reference", "reference"))

    def test_the_source_files_are_not_changed(self):
        before = {p.name: p.read_bytes() for p in ac.CENSUS_DIR.glob("*.csv")}
        self.run_attach()
        self.assertEqual(before, {p.name: p.read_bytes() for p in ac.CENSUS_DIR.glob("*.csv")})

    def test_it_is_deterministic(self):
        self.run_attach()
        first = (self.root / "out" / "testtown-town" / "records" / "census.json").read_bytes()
        self.run_attach()
        self.assertEqual(first, (self.root / "out" / "testtown-town" / "records" / "census.json").read_bytes())

    def test_a_folder_it_did_not_write_is_left_alone(self):
        rec = self.root / "out" / "testtown-town" / "records"
        rec.mkdir(parents=True)
        (rec / "census.json").write_text("{}", encoding="utf-8")
        lines, ok = self.run_attach()
        self.assertFalse(ok)
        self.assertIn("Left untouched", lines[0])
        self.assertEqual((rec / "census.json").read_text(encoding="utf-8"), "{}")

    def test_an_id_that_is_not_a_town_is_refused(self):
        lines, ok = au.attach("Testded", 11, places_path=self.places, reference_path=self.ref, out=self.root / "out")
        self.assertFalse(ok)
        self.assertIn("not a town", lines[0])


class ReferenceCheck(unittest.TestCase):
    def check(self, rows):
        with tempfile.TemporaryDirectory() as tmp:
            places, ref = pathlib.Path(tmp) / "places.csv", pathlib.Path(tmp) / "u.csv"
            write_csv(places, PLACE_FIELDS, PLACES + [place("20", "Othertown", "town", ded="900"),
                                                      place("21", "Other Street", "street", parent="20")])
            write_csv(ref, au.FIELDS, [dict.fromkeys(au.FIELDS, "") | {"authority": "user", "basis": "x"} | r
                                       for r in rows])
            return " | ".join(au.check_reference(ref, places))

    def test_a_good_row_and_an_empty_file_pass(self):
        self.assertEqual(self.check([]), "")
        self.assertEqual(self.check([{"label": "Diamond", "town_logainm_id": "10", "street_logainm_id": "13"}]), "")

    def test_problems_are_reported(self):
        msgs = self.check([
            {"label": "A", "town_logainm_id": "1"},
            {"label": "B", "town_logainm_id": "10", "street_logainm_id": "21"},
            {"label": "C", "town_logainm_id": "10", "street_logainm_id": "1"},
            {"label": "D", "town_logainm_id": "10", "census_year": "1999"},
            {"label": "E", "town_logainm_id": "10", "authority": ""},
            {"label": "E", "town_logainm_id": "10"},
        ])
        for words in ("is not a town", "is not a street of town 10", "is not a street in places.csv",
                      "not a census year", "needs authority", "label repeats"):
            self.assertIn(words, msgs)

    def test_the_committed_file_is_valid(self):
        self.assertEqual(au.check_reference(), [])


class CommittedDonegalReturns(unittest.TestCase):
    """Donegal Town in the committed returns. Needs the town and streets in places.csv (the Logainm snapshot)."""

    @classmethod
    def setUpClass(cls):
        cls.places = place_match.read_csv(place_match.PLACES)
        if not any(r["place_type"] == "town" and r["logainm_id"] == "1414072" for r in cls.places):
            raise unittest.SkipTest("Donegal Town is not in places.csv yet")
        cls.rows, cls.spellings, cls.left = au.plan("Donegal", "1414072", cls.places, au.read_reference())

    def test_most_of_the_street_labelled_records_attach_on_a_basis_that_needs_no_agreement(self):
        # 850 (1901), 1,098 (1911) and 943 (1926) with no agreement, and the labels the user agreed on 2026-12-16
        # (Diamond 182, Tyrconnell Street 73, Meetinghouse Row 65) on top.
        got = {y: len(v) for y, v in self.rows.items()}
        self.assertGreaterEqual(got["1901"], 1185)
        self.assertGreaterEqual(got["1911"], 1098)
        self.assertGreaterEqual(got["1926"], 1081)

    def test_every_attached_row_keeps_its_written_label(self):
        written = {r["st"] for v in self.rows.values() for r in v}
        self.assertIn("Donegal Town: Main Street (part of)", written)
        self.assertIn("Main Street", written)

    def test_what_the_user_has_not_decided_waits(self):
        waiting = {s["spelling"] for v in self.left.values() for s in v}
        for label in ("The Mullans", "The Glebe", "Brighams Court"):
            self.assertIn(label, waiting)

    def test_what_the_user_agreed_is_attached_to_the_agreed_street(self):
        by = {(y, r["st"]): r["sid"] for y, v in self.rows.items() for r in v}
        self.assertEqual(by[("1901", "Diamond")], "1427668")
        self.assertEqual(by[("1926", "Tyrconnell Street")], "1427672")
        self.assertEqual(by[("1911", "Donegal Town: Tyrconnell St. (part of)")], "1427672")
        self.assertEqual(by[("1926", "Meetinghouse Row")], "1427653")
        self.assertEqual(by[("1911", "Donegal Town: New Ross (part of)")], "1427655")
        self.assertEqual(by[("1901", "Main Street")], "1427652")
        self.assertEqual(by[("1901", "Bridge End")], "1427639")
        self.assertEqual(by[("1911", "Donegal Town: Bridge End (part of)")], "1427639")
        self.assertEqual(by[("1901", "Water Lane")], "1427674")
        self.assertEqual(by[("1911", "Donegal Town: Water Lane (part of)")], "1427674")


if __name__ == "__main__":
    unittest.main()
