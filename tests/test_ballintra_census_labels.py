"""Ballintra census labels (work package: Resolve Ballintra census townland variants).

NAI labels the town of Ballintra three ways. All three belong to the one Logainm townland 13776.
The accepted labels are listed explicitly in data/processed/places/census_spelling_review.csv.
These tests read the real repository files and never write to them. Run from the repo root:

    python -m unittest tests.test_ballintra_census_labels -v
"""

import csv
import json
import unittest
from collections import Counter
from pathlib import Path

from tools import attach_census as ac

ROOT = Path(__file__).resolve().parent.parent
BALLINTRA_ID = "13776"
LABELS = ("Ballintra", "Ballintra Town", "Ballintra Town (part of)")
EXPECTED = {"1901": 344, "1911": 363, "1926": 307}


def source_rows(year):
    with (ROOT / "data" / "source" / "census" / f"Ballintra_{year}.csv").open(
            "r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def case_json(name):
    with (ROOT / "townlands" / "ballintra" / "records" / name).open("r", encoding="utf-8") as handle:
        return json.load(handle)


class BallintraCensusLabelTests(unittest.TestCase):
    def test_all_three_labels_resolve_to_one_townland(self):
        """Each label is the exact name or an explicit accepted review row for 13776, in each year."""
        review = ac.read_review()
        for year in ("1911", "1926"):
            for label in LABELS:
                if label == "Ballintra":
                    continue  # matches the Logainm name exactly
                row = review.get(("Ballintra", year, label))
                self.assertIsNotNone(row, f"{label} {year} is missing from the spelling review")
                self.assertEqual(row["status"], "accepted", f"{label} {year}")
                self.assertEqual(row["accepted_logainm_id"], BALLINTRA_ID, f"{label} {year}")

    def test_no_source_label_is_left_unattached(self):
        """Every source row carrying one of the three labels is attached, none twice."""
        match = case_json("census_match.json")["years"]
        for year in EXPECTED:
            labelled = Counter(r["townland"] for r in source_rows(year) if r["townland"] in LABELS)
            attached = {s["spelling"]: s["rows"] for s in match[year]["spellings"]}
            self.assertEqual(dict(labelled), attached, f"{year}: labels attached do not match the source")

    def test_totals(self):
        census = case_json("census.json")
        match = case_json("census_match.json")["years"]
        for year, expected in EXPECTED.items():
            self.assertEqual(len(census[year]), expected, f"{year} people")
            self.assertEqual(match[year]["people"], expected, f"{year} people in census_match")

    def test_no_duplicated_records(self):
        """Attached people equal the source rows with these labels: nothing counted twice."""
        census = case_json("census.json")
        for year in EXPECTED:
            labelled = sum(1 for r in source_rows(year) if r["townland"] in LABELS)
            self.assertEqual(len(census[year]), labelled, f"{year} attached people vs source rows")

    def test_source_files_keep_the_original_labels(self):
        """The source CSVs hold the NAI labels as supplied."""
        for year, expected in (("1911", {"Ballintra": 2, "Ballintra Town": 154, "Ballintra Town (part of)": 207}),
                               ("1926", {"Ballintra": 19, "Ballintra Town": 158, "Ballintra Town (part of)": 130})):
            labelled = Counter(r["townland"] for r in source_rows(year) if r["townland"] in LABELS)
            self.assertEqual(dict(labelled), expected)

    def test_no_new_townland_record(self):
        with (ROOT / "data" / "processed" / "places" / "places.csv").open(encoding="utf-8", newline="") as handle:
            townlands = [r for r in csv.DictReader(handle)
                         if r["place_type"] == "townland" and r["name_en"].startswith("Ballintra")]
        self.assertEqual([r["logainm_id"] for r in townlands], [BALLINTRA_ID])


if __name__ == "__main__":
    unittest.main()
