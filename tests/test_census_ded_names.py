"""Tests for the one rule saying which DED a census row belongs to."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import census_ded_names as cdn  # noqa: E402


def test_a_row_belongs_only_to_the_ded_asked_for():
    assert cdn.row_belongs("Clogher", "Clogher")
    assert cdn.row_belongs(" clogher ", "Clogher")
    assert not cdn.row_belongs("Magheraclogher", "Clogher")


def test_a_shared_file_takes_parts_of_the_ded_only():
    assert cdn.row_belongs("Ballintra Rural", "Ballintra", shared=True)
    assert not cdn.row_belongs("Ballintra Rural", "Ballintra")
    assert not cdn.row_belongs("Ballintrabeg", "Ballintra", shared=True)


def test_foreign_deds_are_counted_for_a_census_file():
    rows = ["Clogher", "Magheraclogher", "Magheraclogher"]
    assert cdn.foreign_deds("Clogher", 1901, rows) == {"Magheraclogher": 2}
    assert cdn.foreign_deds("Ballintra", 1926, ["Ballintra Town", "Ballintra Rural"]) == {}


def test_the_census_files_held_have_no_rows_of_another_ded():
    import csv
    import attach_census
    for ded, files in attach_census.discover_deds().items():
        for year, path in files.items():
            with open(path, encoding="utf-8-sig", newline="") as handle:
                assert cdn.foreign_deds(ded, year, (r["ded"] for r in csv.DictReader(handle))) == {}, path.name
