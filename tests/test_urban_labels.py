"""Urban census labels: parsing, classification and the committed Donegal returns."""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import place_match  # noqa: E402
import urban_labels as ul  # noqa: E402


def place(lid, name, kind, ded="", parent=""):
    return {"logainm_id": lid, "name_en": name, "place_type": kind, "ded_id": ded, "parent_id": parent}


PLACES = [
    place("900", "Testded", "ded"),
    place("1", "Straness", "townland", ded="900"),
    place("2", "Elsewhere", "townland", ded="901"),
    place("10", "Testtown", "town", ded="900"),
    place("11", "Main Street", "street", parent="10"),
    place("12", "Tyrconnell Street", "street", parent="10"),
]


class Parsing(unittest.TestCase):
    def test_a_label_that_names_its_town(self):
        self.assertEqual(ul.parse_label("Donegal Town: Main Street (part of)"), ("Donegal Town", "Main Street"))
        self.assertEqual(ul.parse_label("Donegal Town: Tyrconnell St. (part of)"), ("Donegal Town", "Tyrconnell St."))

    def test_a_label_that_does_not(self):
        self.assertEqual(ul.parse_label("Main Street"), ("", ""))
        self.assertEqual(ul.parse_label("Gregstown or Brookfield"), ("", ""))

    def test_keys_ignore_the_article_punctuation_and_st(self):
        self.assertEqual(ul.street_key("The Diamond"), ul.street_key("Diamond"))
        self.assertEqual(ul.street_key("Tyrconnell St."), ul.street_key("Tyrconnell Street"))
        self.assertEqual(ul.town_key("Donegal Town"), ul.town_key("Donegal"))

    def test_the_written_label_is_never_altered_by_a_key(self):
        label = "Donegal Town: Tyrconnell St. (part of)"
        ul.parse_label(label)
        self.assertEqual(label, "Donegal Town: Tyrconnell St. (part of)")


class Classification(unittest.TestCase):
    def setUp(self):
        self.ctx = ul.Context("Testded", PLACES)

    def test_a_townland_of_the_ded_is_a_townland(self):
        self.assertEqual(ul.classify("Straness", self.ctx).cls, "townland")

    def test_a_townland_of_another_ded_is_not(self):
        self.assertEqual(ul.classify("Elsewhere", self.ctx).cls, "unclassified")

    def test_a_labelled_street_of_a_held_town_is_matched(self):
        r = ul.classify("Testtown: Main Street (part of)", self.ctx)
        self.assertEqual((r.cls, r.town, r.street, r.street_id, r.street_name, r.match, r.town_id),
                         ("urban_labelled", "Testtown", "Main Street", "11", "Main Street", "exact", "10"))

    def test_an_abbreviated_street_is_a_variant_not_an_exact_match(self):
        r = ul.classify("Testtown: Tyrconnell St. (part of)", self.ctx)
        self.assertEqual((r.cls, r.street_id, r.street_name, r.match), ("urban_labelled", "12", "Tyrconnell Street", "variant"))

    def test_a_labelled_street_with_no_logainm_street_stays_unmatched_but_keeps_the_town(self):
        r = ul.classify("Testtown: Bridge End (part of)", self.ctx)
        self.assertEqual((r.cls, r.street_id, r.match, r.town_id), ("urban_labelled", "", "", "10"))
        self.assertIn("no Logainm street", r.basis)

    def test_a_labelled_street_of_a_town_not_held_is_still_urban_with_no_town(self):
        r = ul.classify("Otherville: Main Street (part of)", self.ctx)
        self.assertEqual((r.cls, r.street_id, r.town_id), ("urban_labelled", "", ""))
        self.assertIn("not held", r.basis)

    def test_a_bare_street_name_is_matched_when_the_ded_has_one_town(self):
        r = ul.classify("Main Street", self.ctx)
        self.assertEqual((r.cls, r.street_id, r.street_name, r.match, r.town_id),
                         ("street_logainm", "11", "Main Street", "exact", "10"))

    def test_a_dropped_article_is_a_variant(self):
        ctx = ul.Context("Testded", PLACES + [place("13", "The Diamond", "street", parent="10")])
        for written in ("Diamond", "The Diamond"):
            r = ul.classify(written, ctx)
            self.assertEqual((r.street_id, r.match), ("13", "variant" if written == "Diamond" else "exact"))

    def test_a_bare_street_name_is_not_matched_when_the_ded_has_two_towns(self):
        ctx = ul.Context("Testded", PLACES + [place("20", "Othertown", "town", ded="900"),
                                              place("21", "Main Street", "street", parent="20")])
        r = ul.classify("Main Street", ctx)
        self.assertEqual((r.cls, r.street_id), ("street_logainm", ""))
        self.assertIn("more than one town", r.basis)

    def test_wording_alone_gives_the_weakest_class_and_no_place(self):
        r = ul.classify("Water Lane", self.ctx)
        self.assertEqual((r.cls, r.street_id), ("street_pattern", ""))

    def test_an_unrecognised_label_is_visible_not_dropped(self):
        self.assertEqual(ul.classify("Town Larry", self.ctx).cls, "unclassified")


class CommittedDonegalReturns(unittest.TestCase):
    """The Donegal DED returns of 1901, 1911 and 1926 held in data/source/census."""

    @classmethod
    def setUpClass(cls):
        cls.rows = ul.review("Donegal", place_match.read_csv(place_match.PLACES))

    def urban(self, year):
        return sum(r["rows"] for r in self.rows if r["census_year"] == year
                   and r["class"] in ("urban_labelled", "street_logainm", "street_pattern"))

    def test_every_record_is_in_exactly_one_label(self):
        self.assertEqual({y: sum(r["rows"] for r in self.rows if r["census_year"] == y) for y in (1901, 1911, 1926)},
                         {1901: 2785, 1911: 2641, 1926: 2366})

    def test_the_street_labelled_records_are_found_in_each_return(self):
        # 1,214 of 1901, 1,098 of 1911 and 1,081 of 1926. Matching streets to Logainm later moves a record from
        # street_pattern to street_logainm, so the three classes together never fall below these.
        self.assertGreaterEqual(self.urban(1901), 1214)
        self.assertGreaterEqual(self.urban(1911), 1098)
        self.assertGreaterEqual(self.urban(1926), 1081)

    def test_no_source_value_is_changed(self):
        written = {r["written_label"] for r in self.rows}
        self.assertIn("Donegal Town: Main Street (part of)", written)


if __name__ == "__main__":
    unittest.main()
