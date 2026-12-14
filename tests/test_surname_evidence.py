"""Tests for the cross-source surname evidence tool."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import surname_evidence as se  # noqa: E402


def index(records):
    i = se.Index.__new__(se.Index)
    i.variants, i.records = {}, records
    i.townlands = {"1": {"name_en": "Somewhere", "civil_parish_id": "9"}}
    return i


def rec(source, surname, ref, townland="1"):
    return se.Record(source, surname.lower(), surname, townland, "9", ref, "")


def test_odd_spelling_is_listed():
    i = index([rec("census 1901", "Harley", "a"), rec("census 1911", "Harley", "b"),
               rec("census 1926", "Marley", "c")])
    [row] = list(se.differences(i, i.records))
    assert (row["source"], row["surname"], row["near_form"]) == ("census 1926", "Marley", "Harley")


def test_one_supporting_source_is_not_enough():
    i = index([rec("census 1901", "Harley", "a"), rec("census 1926", "Marley", "c")])
    assert list(se.differences(i, i.records)) == []


def test_lookup_counts_records_once_and_excludes_the_one_under_review():
    i = index([rec("census 1901", "McKee", "house_1"), rec("census 1901", "McKee", "house_1"),
               rec("Tawnawilly register", "McKee", "TAW-B-p004-r1")])
    summary = se.summarise(i, i.usable(["TAW-B-p004"]), "McKee", "1")
    assert summary["townland"] == {"census 1901": 1}
