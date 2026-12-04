"""Where NAI spells a DED differently from the place register (data/reference/census_ded_names.csv).

The spelling is used to ask NAI for the rows and to recognise them. Source files are saved as
supplied and keep it; their file names use the register name.
"""
import csv
import pathlib

FILE = pathlib.Path(__file__).resolve().parent.parent / "data" / "reference" / "census_ded_names.csv"


def nai_name(ded_name: str, year: int, path: pathlib.Path | None = None) -> str:
    """NAI's spelling of a register DED name in one census year (the register name if there is no row)."""
    path = path or FILE
    if path.is_file():
        with path.open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                if row["name_en"].casefold() == ded_name.casefold() and int(row["census_year"]) == int(year):
                    return row["nai_name"]
    return ded_name
