import csv
import datetime as dt
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import place_match  # noqa: E402
import register_cross_check as check  # noqa: E402

RAW = ROOT / "data/source/nli_parish/tawnawilly/raw/tawnawilly_baptisms_raw.csv"


class RegisterCrossCheckTests(unittest.TestCase):
    def test_civil_dates(self):
        self.assertEqual(check.civil_date("Thirtyfirst December 1873"), dt.date(1873, 12, 31))
        self.assertEqual(check.civil_date("Twenty Fourth December 1879"), dt.date(1879, 12, 24))
        self.assertEqual(check.civil_date("27 July 1913"), dt.date(1913, 7, 27))

    def test_denis_callaghan_keeps_the_written_word_and_takes_the_civil_townland(self):
        found = {m["row_id"]: m for m in check.matches()}["TAW-B-p009-r94"]
        self.assertEqual(found["civil_id"], "CIV-B-donegal-1874-075")
        self.assertEqual((found["as_written"], found["townland"]), ("Barness", "Ardinawark"))

    def test_a_re_read_row_that_differs_from_a_civil_birth_cites_it(self):
        """The gate that was missing when p009 no. 94 was changed without looking at the civil birth held."""
        with open(RAW, encoding="utf-8-sig", newline="") as handle:
            raw = {r["row_id"]: r for r in csv.DictReader(handle)}
        held, aliases = place_match.townlands(), place_match.aliases()
        for m in check.matches():
            row = raw[m["row_id"]]
            named = place_match.resolve(m["civil_place"], held, aliases, first_segment=True)[0]
            if row["resolution_by"] == "claude" and named and not m["written_agrees"]:
                self.assertIn(m["civil_id"], row["comment"] + row["resolution_note"], m["row_id"])


if __name__ == "__main__":
    unittest.main()
