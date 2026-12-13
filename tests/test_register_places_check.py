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

import place_match as pm  # noqa: E402


def make_ctx(parish=(), elsewhere=(), aliases=()):
    """A Context from small invented lists: parish [(id, name)], elsewhere [name], aliases [(alias, id, name)]."""
    p, e, al = rpc.Names(), rpc.Names(), rpc.Names()
    held, alias_rows, ids = {}, {}, set()
    for lid, name in parish:
        ids.add(lid)
        held.setdefault(pm.key(name), []).append((lid, name))
        for part in name.split(" or "):
            p.add(part, name)
    for name in elsewhere:
        e.add(name, name)
    for alias, lid, name in aliases:
        al.add(alias, name)
        alias_rows[pm.key(alias)] = {"alias": alias, "logainm_id": lid, "townland": name}
    return rpc.Context(p, e, al, held, alias_rows, ids)


CTX = make_ctx(parish=[("1", "Mullanasole"), ("2", "Ballintra"), ("3", "Cormullin")],
               elsewhere=["Clogher", "Druminnin"], aliases=[("Mullinasole", "1", "Mullanasole")])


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
        return rpc.classify(raw, CTX)

    def test_exact_parish_name(self):
        self.assertEqual(self.check("Ballintra"), ("in_parish", "Ballintra", "1.00"))

    def test_verified_alias(self):
        self.assertEqual(self.check("Mullinasole"), ("verified_alias", "Mullanasole", "1.00"))

    def test_parish_name_wins_over_alias(self):
        ctx = make_ctx(parish=[("2", "Ballintra")], aliases=[("Ballintra", "9", "Something else")])
        self.assertEqual(rpc.classify("Ballintra", ctx)[0], "in_parish")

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
        names = ("Mullanasole", "Mullanasole Barr", "Ardeelan Lower", "Ardeelan Upper", "Rath Mountain", "Rath",
                 "Ardbane or Laghy Barr", "Laghy")
        self.ctx = make_ctx(parish=[(str(i), n) for i, n in enumerate(names, 1)])

    def check(self, raw, ctx=None):
        return rpc.classify(raw, ctx or self.ctx)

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
        ctx = make_ctx(parish=[("1", "Mullanasole"), ("2", "Mullanasole Barr")],
                       aliases=[("Mullinasole Barr", "2", "Mullanasole Barr")])
        self.assertEqual(self.check("Mullinasole Barr", ctx), ("verified_alias", "Mullanasole Barr", "1.00"))


class RealFileTests(unittest.TestCase):
    def test_the_reference_lists_load(self):
        ctx = rpc.load()
        self.assertEqual(len(ctx.parish_ids), 106)     # Drumhome civil parish in places.csv
        self.assertTrue(ctx.elsewhere)
        self.assertIn(rpc.key("Mullinasole"), ctx.alias)

    def test_every_drumhome_register_alias_points_to_a_parish_townland(self):
        ctx = rpc.load()
        names = {n for names in ctx.parish.all.values() for n in names}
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


class ExternalAndVillagePlaceTests(unittest.TestCase):
    """Places the user identified in the unmatched review: external places and villages within a townland."""

    def test_an_external_place_is_classified_not_forced_into_a_townland(self):
        ctx = rpc.load()
        for written in ("Sligo", "Enniskillen", "Co. Leitrim", "Letterbarrow", "Pettigo"):
            status, name, _ = rpc.classify(written, ctx)
            self.assertEqual(status, "external", written)

    def test_an_external_place_is_not_listed_as_unplaced(self):
        import unplaced_report
        self.assertIn("external", unplaced_report.DRUMHOME_PLACED)

    def test_a_village_is_mapped_to_its_townland(self):
        ctx = rpc.load()
        self.assertEqual(rpc.classify("Bridgetown", ctx)[:2], ("verified_alias", "Drumaneel"))
        self.assertEqual(rpc.classify("Laghey", ctx)[:2], ("verified_alias", "Laghy"))

    def test_the_external_places_file_names_each_place(self):
        import csv
        with (ROOT / "data/reference/external_places.csv").open(encoding="utf-8-sig", newline="") as h:
            rows = list(csv.DictReader(h))
        self.assertEqual(len(rows), 8)
        for r in rows:
            self.assertTrue(r["written"] and r["identification"] and r["region"] and r["status"] == "verified")

    def test_the_written_name_is_kept_beside_the_townland(self):
        import csv
        path = ROOT / "data/source/nli_parish/drumhome/normalised/drumhome_baptisms_normalised.csv"
        with path.open(encoding="utf-8-sig", newline="") as h:
            rows = {r["row_id"]: r for r in csv.DictReader(h)}
        row = rows["DRH-B-p004-r11"]
        self.assertEqual((row["residence_as_written"], row["townland"]), ("Bridgetown", "Drumaneel"))
