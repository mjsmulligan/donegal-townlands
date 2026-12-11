"""Tests for tools/register_places_check.py, the Drumhome residence check.

The unit tests use small invented place lists. The last test runs the check over the committed raw files
to confirm it reads every row and never fails on them. It does not test which residences match, since that
changes as pages are read and aliases are verified.
"""
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import register_places_check as rpc  # noqa: E402

PARISH = {rpc.key("Mullanasole"): "Mullanasole", rpc.key("Ballintra"): "Ballintra",
          rpc.key("Cormullin"): "Cormullin"}
ELSEWHERE = {rpc.key("Clogher"): "Clogher", rpc.key("Druminnin"): "Druminnin"}
ALIAS = {rpc.key("Mullinasole"): "Mullanasole"}


class KeyTests(unittest.TestCase):
    def test_key_ignores_case_punctuation_doubt_marks_and_suffixes(self):
        self.assertEqual(rpc.key("Ballintra"), "ballintra")
        self.assertEqual(rpc.key("BALLINTRA [?]"), "ballintra")
        self.assertEqual(rpc.key("Murvagh Lower"), rpc.key("Murvagh"))
        self.assertEqual(rpc.key("Rath Mountain"), rpc.key("Rath"))
        self.assertEqual(rpc.key("Drumchory Glebe"), rpc.key("Drumchory"))
        self.assertEqual(rpc.key("Mc Gee's"), "mcgee")

    def test_suffix_inside_a_word_is_kept(self):
        # "Westport" is not "West" + "port": the suffix rule works on whole words only.
        self.assertEqual(rpc.key("Westport"), "westport")


class FieldTests(unittest.TestCase):
    def test_baptism_residence_is_the_sixth_part(self):
        reading = "17 Jun 1866 | Margarita Brady | B: 9 Jun 1866 | F: Joannes Brady | M: Anna Scott | Ballintra | S: x"
        self.assertEqual(list(rpc.fields("baptisms", reading)), [("residence", "Ballintra")])

    def test_short_baptism_reading_yields_nothing(self):
        self.assertEqual(list(rpc.fields("baptisms", "17 Jun 1866 | Margarita Brady")), [])

    def test_marriage_residences_come_from_r_pr_and_wr_split_on_semicolons(self):
        reading = ("12 Aug 1866 | A x B | R: Cornullin; Ballintra | Par: C; D | PR: Cornullin; Cornullin "
                   "| Imp: Nullum | W: E; F | WR: Drumcroil; Drumcroil | Pchus")
        got = list(rpc.fields("marriages", reading))
        self.assertEqual([t for t, _ in got], ["R", "R", "PR", "PR", "WR", "WR"])
        self.assertEqual(got[1], ("R", "Ballintra"))

    def test_marriage_ignores_witness_names_and_parents(self):
        got = list(rpc.fields("marriages", "1866 | A x B | Par: Ballintra; Ballintra | W: Ballintra; Ballintra"))
        self.assertEqual(got, [])


class ClassifyTests(unittest.TestCase):
    def check(self, raw):
        return rpc.classify(raw, PARISH, ELSEWHERE, ALIAS)

    def test_exact_parish_name(self):
        self.assertEqual(self.check("Ballintra"), ("in_parish", "Ballintra", "1.00"))

    def test_verified_alias(self):
        self.assertEqual(self.check("Mullinasole"), ("verified_alias", "Mullanasole", "1.00"))

    def test_parish_name_wins_over_alias(self):
        alias = {rpc.key("Ballintra"): "Something else"}
        self.assertEqual(rpc.classify("Ballintra", PARISH, ELSEWHERE, alias)[0], "in_parish")

    def test_near_parish_offers_candidates_and_a_similarity(self):
        status, cand, sim = self.check("Ballintrae")
        self.assertEqual((status, cand), ("near_parish", "Ballintra"))
        self.assertGreaterEqual(float(sim), 0.72)

    def test_known_and_near_elsewhere(self):
        self.assertEqual(self.check("Clogher")[0:2], ("known_elsewhere", "Clogher"))
        self.assertEqual(self.check("Druminnen")[0:2], ("near_elsewhere", "Druminnin"))

    def test_not_read_markers(self):
        for raw in ("", "illegible", "blank", "not read", "[?]"):
            self.assertEqual(self.check(raw)[0], "not_read", raw)

    def test_unmatched(self):
        self.assertEqual(self.check("Zzyzx"), ("unmatched", "", ""))

    def test_doubtful_reading_still_matches_but_keeps_its_mark(self):
        self.assertEqual(self.check("Ballintra[?]")[0], "in_parish")


class SuffixCollisionTests(unittest.TestCase):
    """Townlands that differ only by a suffix must not hide each other (found 2026-12-07)."""
    def setUp(self):
        self.parish = rpc.Names()
        for name in ("Mullanasole", "Mullanasole Barr", "Ardeelan Lower", "Ardeelan Upper", "Rath Mountain", "Rath"):
            self.parish.add(name, name)
        self.parish.add("Laghy Barr", "Ardbane or Laghy Barr")
        self.parish.add("Ardbane", "Ardbane or Laghy Barr")
        self.parish.add("Laghy", "Laghy")

    def check(self, raw):
        return rpc.classify(raw, self.parish, rpc.Names(), rpc.Names())

    def test_a_full_name_matches_its_own_townland(self):
        self.assertEqual(self.check("Mullanasole"), ("in_parish", "Mullanasole", "1.00"))
        self.assertEqual(self.check("Mullanasole Barr"), ("in_parish", "Mullanasole Barr", "1.00"))
        self.assertEqual(self.check("Rath"), ("in_parish", "Rath", "1.00"))
        self.assertEqual(self.check("Laghy"), ("in_parish", "Laghy", "1.00"))
        self.assertEqual(self.check("Laghy Barr"), ("in_parish", "Ardbane or Laghy Barr", "1.00"))

    def test_a_name_without_its_suffix_lists_every_candidate(self):
        status, cand, _ = self.check("Ardeelan")
        self.assertEqual(status, "parish_ambiguous")
        self.assertEqual(cand, "Ardeelan Lower; Ardeelan Upper")

    def test_a_different_suffix_spelling_still_reaches_the_candidates(self):
        status, cand, _ = self.check("Mullanasole Upper")
        self.assertEqual(status, "parish_ambiguous")
        self.assertEqual(set(cand.split("; ")), {"Mullanasole", "Mullanasole Barr"})

    def test_an_exact_alias_beats_a_suffix_match(self):
        alias = rpc.Names()
        alias.add("Mullinasole Barr", "Mullanasole Barr")
        self.assertEqual(rpc.classify("Mullinasole Barr", self.parish, rpc.Names(), alias),
                         ("verified_alias", "Mullanasole Barr", "1.00"))


class RealFileTests(unittest.TestCase):
    def test_the_reference_lists_load(self):
        parish, elsewhere, alias = rpc.load()
        names = {n for names in parish.all.values() for n in names}
        self.assertGreaterEqual(len(names), 100)       # Drumhome lists 106 townlands
        self.assertTrue(elsewhere)
        self.assertIn(rpc.key("Mullinasole"), alias)

    def test_every_drumhome_register_alias_points_to_a_parish_townland(self):
        parish, _, _ = rpc.load()
        names = {n for names in parish.all.values() for n in names}
        import csv
        with (ROOT / "data/reference/place_aliases.csv").open(encoding="utf-8-sig", newline="") as h:
            for r in csv.DictReader(h):
                if "Drumhome parish register" in r["basis"]:
                    self.assertIn(r["townland"], names, r["alias"])

    def test_the_check_runs_over_both_raw_files(self):
        for kind in ("baptisms", "marriages"):
            out = subprocess.run([sys.executable, str(ROOT / "tools/register_places_check.py"), kind],
                                 capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
            self.assertEqual(out.returncode, 0, out.stderr)
            lines = out.stdout.splitlines()
            self.assertEqual(lines[0], "row_id,field,as_read,doubtful,status,candidates,similarity")
            self.assertGreater(len(lines), 1)


if __name__ == "__main__":
    unittest.main()
