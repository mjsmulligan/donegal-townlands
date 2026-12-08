"""Tests for tools/register_surname_check.py, the register surname check against census and Griffith's.

The unit tests use invented readings. The last test runs the check over the committed files to confirm
it reads every register without failing and writes only known tiers. It does not test which surnames
match, since that changes as pages are read and census files are added.
"""
import csv
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import register_surname_check as rsc  # noqa: E402


class SurnameTests(unittest.TestCase):
    def test_last_word_is_the_surname(self):
        self.assertEqual(rsc.surname_of("Patricius McGlinchy"), ("McGlinchy", False))

    def test_doubt_mark_is_removed_and_reported(self):
        self.assertEqual(rsc.surname_of("Patricius Rain[?]"), ("Rain", True))
        self.assertEqual(rsc.surname_of("Charles Kearney?"), ("Kearney", True))

    def test_separate_prefix_joins_the_surname(self):
        self.assertEqual(rsc.surname_of("Joannes Mc Gee")[0], "Mc Gee")
        self.assertEqual(rsc.surname_of("Maria O' Donnell")[0], "O'Donnell")

    def test_forename_alone_ditto_and_fragments_give_no_surname(self):
        self.assertEqual(rsc.surname_of("Patrick")[0], None)
        self.assertEqual(rsc.surname_of("Margt. Do.")[0], None)
        self.assertEqual(rsc.surname_of("Joannes McCo[...]")[0], None)

    def test_an_aside_in_brackets_is_not_the_surname(self):
        self.assertEqual(rsc.surname_of("Chas. Johnston (alias Tullybrock)")[0], "Johnston")


class PeopleTests(unittest.TestCase):
    def test_baptism_family_takes_the_residence_and_sponsors_do_not(self):
        reading = ("18 Nov 1866 | Joannes Rain[?] | B: 13 Nov 1866 | F: Patricius Rain[?] | M: Brigida Browne"
                   " | Ballintra | S: Joannes Rain; Anna Rain | Joannes Ward Pchus")
        got = list(rsc.people(reading, "baptism", True))
        self.assertEqual(got[0], ("child", "Joannes Rain[?]", "Ballintra"))
        self.assertIn(("father", "Patricius Rain[?]", "Ballintra"), got)
        self.assertIn(("mother", "Brigida Browne", "Ballintra"), got)
        self.assertIn(("sponsor", "Anna Rain", ""), got)
        self.assertNotIn("Joannes Ward Pchus", [n for _, n, _ in got])

    def test_child_without_surname_is_left_out(self):
        reading = "Jan 1873 | James Michael | F: Jas. Timmony | M: Harriet Mulreany | Town | S: P. Kelly | P.K."
        got = list(rsc.people(reading, "baptism", False))
        self.assertNotIn("child", [r for r, _, _ in got])
        self.assertIn(("father", "Jas. Timmony", "Town"), got)

    def test_marriage_pairs_each_person_with_their_residence(self):
        reading = ("1 Oct 1866 | Patricius Slevin x Anna McCartney | R: Drumennellen; Ballymagroarty"
                   " | Par: Jacobi Slevin et Brigidae Devin[?]; Joannis McCartney et Mariae McCafferty"
                   " | PR: Drumennellen; Glasbolly | Imp: Nullum | W: Terentius Magee; Maria Slevin"
                   " | WR: Ballyshannon; Drumennellen | Joannes Ward Pchus")
        got = list(rsc.people(reading, "marriage", True))
        self.assertIn(("bride", "Anna McCartney", "Ballymagroarty"), got)
        self.assertIn(("bride_mother", "Mariae McCafferty", "Glasbolly"), got)
        self.assertIn(("groom_mother", "Brigidae Devin[?]", "Drumennellen"), got)
        self.assertIn(("witness", "Terentius Magee", "Ballyshannon"), got)

    def test_marriage_without_residences_still_yields_people(self):
        got = list(rsc.people("19 Jan 1873 | Danl. Martin x Anne Tinney | W: Peter Slevin; Mary Gallagher | P.K.",
                              "marriage", True))
        self.assertIn(("groom", "Danl. Martin", ""), got)
        self.assertIn(("witness", "Mary Gallagher", ""), got)


class MatchTests(unittest.TestCase):
    def test_only_verified_variants_link_spellings(self):
        rows = [{"status": "verified", "spellings": ["Gildea", "Guildea"]},
                {"status": "proposed", "spellings": ["Quin", "Quinn"]}]
        v = rsc.variant_keys(rows)
        table = {"guildea": {"1901 census"}, "quinn": {"1911 census"}}
        self.assertEqual(rsc.find("gildea", v, table), ("guildea", {"1901 census"}))
        self.assertEqual(rsc.find("quin", v, table), (None, set()))

    def test_exact_spelling_matches_without_the_dictionary(self):
        self.assertEqual(rsc.find("quinn", {}, {"quinn": {"Griffith's"}})[0], "quinn")


class RunTests(unittest.TestCase):
    def test_runs_over_committed_files(self):
        with tempfile.TemporaryDirectory() as d:
            out = pathlib.Path(d) / "check.csv"
            rsc.main(["--out", str(out)])
            rows = list(csv.DictReader(open(out, encoding="utf-8", newline="")))
        self.assertTrue(rows)
        self.assertEqual(set(rows[0]), set(rsc.FIELDS))
        self.assertTrue({r["tier"] for r in rows} <= set(rsc.TIERS))
        self.assertTrue({r["register"] for r in rows} <= set(rsc.REGISTERS))


if __name__ == "__main__":
    unittest.main()
