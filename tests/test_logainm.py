"""Tests for the Logainm snapshot and place table tools.

The responses below are SYNTHETIC. They follow the field names that GRA's
fetch_places.py reads (nameEN, categories, includedIn, geography, placenames)
but are not real Logainm data and invented IDs are used. The real response
shape must be confirmed against a live snapshot (see GAZETTEER_SPEC.md).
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

DATE = "2026-01-01"

DED = {
    "id": 900001, "nameEN": "Testded",
    "categories": [{"id": "ED", "nameEN": "Electoral Division"}],
    "includedIn": [{"id": 900100, "nameEN": "Test County", "category": {"id": "CON", "nameEN": "County"}}],
}
TOWNLAND = {
    "id": 900002, "nameEN": "Testland Upper",
    "placenames": [{"language": "ga", "wording": "An Tulach Uachtarach"}],
    "categories": [{"id": "BF", "nameEN": "Townland"}],
    "geography": {"coordinates": [{"latitude": "54.7", "longitude": "-8.1"}]},
    "includedIn": [
        {"id": 900100, "nameEN": "Test County", "category": {"id": "CON", "nameEN": "County"}},
        {"id": 900200, "nameEN": "Test Barony", "category": {"id": "BAR", "nameEN": "Barony"}},
        {"id": 900300, "nameEN": "Test Parish", "category": {"id": "PAR", "nameEN": "Civil Parish"}},
    ],
}
CHILDREN = {"count": 1, "results": [{"id": 900002}]}


def make_snapshot(base: pathlib.Path, townland=TOWNLAND):
    raw = base / DATE / "raw"
    raw.mkdir(parents=True)
    rows = []
    for name, kind, lid, data in [
        ("place_900001.json", "place", 900001, DED),
        ("children_900001_p1.json", "children", 900001, CHILDREN),
        ("place_900002.json", "place", 900002, townland),
    ]:
        content = json.dumps(data).encode()
        (raw / name).write_bytes(content)
        rows.append({"file": f"raw/{name}", "kind": kind, "logainm_id": lid, "query": "test",
                     "retrieved_at": "2026-01-01T00:00:00Z", "sha256": logainm.sha256_bytes(content),
                     "licence_note": logainm.LICENCE_NOTE})
    logainm.write_manifest(DATE, rows)


class LogainmTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.original = logainm.SNAPSHOT_ROOT
        logainm.SNAPSHOT_ROOT = pathlib.Path(self.tmp.name)
        self.addCleanup(setattr, logainm, "SNAPSHOT_ROOT", self.original)

    def test_parse_townland(self):
        row = logainm.place_row(TOWNLAND, 900002, DATE)
        self.assertEqual(row["name_en"], "Testland Upper")
        self.assertEqual(row["name_ga"], "An Tulach Uachtarach")
        self.assertEqual(row["place_type"], "townland")
        self.assertEqual((row["county_id"], row["barony_id"], row["civil_parish_id"]), (900100, 900200, 900300))
        self.assertEqual((row["latitude"], row["longitude"]), (54.7, -8.1))

    def test_ded_taken_from_fetch_root(self):
        make_snapshot(logainm.SNAPSHOT_ROOT)
        rows = {r["logainm_id"]: r for r in logainm.build_rows(DATE)}
        self.assertEqual(rows[900002]["ded_id"], 900001)
        self.assertEqual(rows[900001]["place_type"], "ded")

    def test_build_is_deterministic(self):
        make_snapshot(logainm.SNAPSHOT_ROOT)
        out = pathlib.Path(self.tmp.name) / "places.csv"
        logainm.write_places(logainm.build_rows(DATE), out)
        first = out.read_bytes()
        logainm.write_places(logainm.build_rows(DATE), out)
        self.assertEqual(first, out.read_bytes())
        with out.open(encoding="utf-8", newline="") as stream:
            self.assertEqual(csv.DictReader(stream).fieldnames, logainm.PLACE_FIELDS)

    def test_changed_raw_file_fails_verification(self):
        make_snapshot(logainm.SNAPSHOT_ROOT)
        self.assertEqual(logainm.verify_snapshot(DATE), [])
        path = logainm.SNAPSHOT_ROOT / DATE / "raw" / "place_900002.json"
        path.write_bytes(path.read_bytes() + b" ")
        self.assertEqual(len(logainm.verify_snapshot(DATE)), 1)

    def test_notes_and_citations_are_flagged(self):
        flagged = dict(TOWNLAND, notes="Explanatory text", placenames=[
            {"language": "ga", "wording": "X", "citations": [{"text": "from a source"}]}])
        paths = logainm.suspect_paths(flagged)
        self.assertTrue(any(p == "notes" for p in paths))
        self.assertTrue(any("citations" in p for p in paths))
        self.assertEqual(logainm.suspect_paths(TOWNLAND), [])

    def test_merge_keeps_existing_and_replaces_same_id(self):
        old = [{"logainm_id": "1", "name_en": "Old"}, {"logainm_id": "2", "name_en": "Keep"}]
        new = [{"logainm_id": 1, "name_en": "New"}, {"logainm_id": 3, "name_en": "Added"}]
        merged = logainm.merge_rows(old, new)
        self.assertEqual([r["name_en"] for r in merged], ["New", "Keep", "Added"])

    def test_parish_filter_keeps_the_ded_rows_its_townlands_name(self):
        # A DED has no civil parish in Logainm (it sits under the county), as in the 2026-12-07 Drumhome build.
        ded = logainm.place_row(DED, 900001, DATE)
        self.assertEqual(ded["civil_parish_id"], "")
        town = logainm.place_row(TOWNLAND, 900002, DATE, 900001, "ded")
        other = dict(town, logainm_id=900003, name_en="Elsewhere", civil_parish_id=900999)
        other_ded = dict(ded, logainm_id=900004, name_en="Other DED")
        kept = logainm.filter_parish([other_ded, ded, town, other], 900300)
        self.assertEqual([r["logainm_id"] for r in kept], [900001, 900002])
        self.assertEqual(logainm.missing_parents(kept), [])

    def test_missing_parents_names_a_ded_without_a_row(self):
        town = logainm.place_row(TOWNLAND, 900002, DATE, 900001, "ded")
        self.assertEqual(logainm.missing_parents([town]), ["900001"])

    def correction(self, **kw):
        c = {"logainm_id": "900002", "name_en": "Testland Upper", "field": "ded_id",
             "logainm_value": "900001", "corrected_value": "900009", "status": "verified"}
        c.update(kw)
        return c

    def test_a_verified_correction_replaces_the_logainm_value(self):
        town = logainm.place_row(TOWNLAND, 900002, DATE, 900001, "ded")
        rows, notes = logainm.apply_corrections([town], [self.correction()])
        self.assertEqual(rows[0]["ded_id"], "900009")
        self.assertIn("corrected", notes[0])

    def test_a_correction_is_not_applied_once_logainm_has_changed(self):
        town = dict(logainm.place_row(TOWNLAND, 900002, DATE, 900001, "ded"), ded_id=900005)
        rows, notes = logainm.apply_corrections([town], [self.correction()])
        self.assertEqual(rows[0]["ded_id"], 900005)
        self.assertIn("review it", notes[0])

    def test_an_already_applied_correction_is_silent(self):
        town = dict(logainm.place_row(TOWNLAND, 900002, DATE, 900001, "ded"), ded_id="900009")
        self.assertEqual(logainm.apply_corrections([town], [self.correction()])[1], [])

    def test_only_verified_corrections_of_parent_fields_are_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "c.csv"
            fields = list(self.correction())
            with path.open("w", encoding="utf-8", newline="") as h:
                w = csv.DictWriter(h, fieldnames=fields)
                w.writeheader()
                w.writerow(self.correction())
                w.writerow(self.correction(logainm_id="900003", status="proposed"))
            self.assertEqual([r["logainm_id"] for r in logainm.read_corrections(path)], ["900002"])
            with path.open("a", encoding="utf-8", newline="") as h:
                csv.DictWriter(h, fieldnames=fields).writerow(self.correction(field="name_en"))
            with self.assertRaises(ValueError):
                logainm.read_corrections(path)

    def test_committed_place_table_carries_every_verified_correction(self):
        rows = {str(r["logainm_id"]): r for r in logainm.read_places()}
        for c in logainm.read_corrections():
            self.assertEqual(rows[c["logainm_id"]][c["field"]], c["corrected_value"], c["name_en"])

    def test_committed_place_table_has_a_row_for_every_ded_a_townland_names(self):
        rows = logainm.read_places()
        self.assertEqual(logainm.missing_parents(rows), [],
                         "re-run the Logainm snapshot workflow with these DED ids so their rows are added")


if __name__ == "__main__":
    unittest.main()
