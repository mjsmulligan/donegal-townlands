"""Where NAI spells a DED differently from the place register (data/reference/census_ded_names.csv).

The spelling is used to ask NAI for the rows and to recognise them. Source files are saved as
supplied and keep it; their file names use the register name.

Where NAI holds one DED that the register divides into two or more (NAI's single Ballintra for the
register's Ballintra (Ballyshannon) and Ballintra (Donegal)), each register DED has a row giving the
same NAI name. NAI's rows cannot be split by DED without changing the file, so the DEDs share one
file named after NAI's DED, saved as supplied, and each row is placed in its register DED by its
townland when census returns are attached (DECISIONS.md, 2026-12-09).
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


def row_belongs(row_ded: str, nai: str, shared: bool = False) -> bool:
    """Whether a census row's DED is the DED asked for.

    NAI's search matches a DED name as a substring, so the Clogher query also returns the Magheraclogher DED
    (west Donegal). A row belongs only when its DED is exactly the name asked for. A shared file, where NAI
    may divide its DED in a year (Ballintra Rural and Ballintra Town in 1926), also takes names that begin with
    it and continue after a space. This one rule is used when files are acquired, checked and read."""
    row_ded, nai = (row_ded or "").strip().casefold(), nai.casefold()
    return row_ded == nai or (shared and row_ded.startswith(nai + " "))


def foreign_deds(file_ded: str, year: int, row_deds, path: pathlib.Path | None = None) -> dict:
    """{DED name: rows} for the rows of a census file that belong to another DED."""
    nai = nai_name(file_ded, year, path)
    shared = bool(sharing(nai, year, path))
    out: dict = {}
    for d in row_deds:
        if not row_belongs(d, nai, shared):
            out[d] = out.get(d, 0) + 1
    return out


def _rows(path: pathlib.Path | None = None) -> list[dict]:
    path = path or FILE
    if not path.is_file():
        return []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def sharing(nai: str, year: int | None = None, path: pathlib.Path | None = None) -> list[dict]:
    """The register DEDs that NAI holds as the one DED `nai`, in `year` (any year if None).

    Returned only where two or more register DEDs share the name; one DED spelt differently by NAI
    (Lough Eask) keeps its own file and is not shared."""
    rows = [r for r in _rows(path) if r["nai_name"].casefold() == nai.casefold()
            and (year is None or int(r["census_year"]) == int(year))]
    ids = {r["ded_id"] for r in rows}
    if len(ids) < 2:
        return []
    seen, out = set(), []
    for r in rows:
        if r["ded_id"] not in seen:
            seen.add(r["ded_id"])
            out.append(r)
    return out


def shared_name(ded_id: str, year: int, path: pathlib.Path | None = None) -> str | None:
    """NAI's DED name when the register DED `ded_id` shares one NAI DED with another, else None."""
    for r in _rows(path):
        if r["ded_id"] == ded_id and int(r["census_year"]) == int(year):
            return r["nai_name"] if sharing(r["nai_name"], year, path) else None
    return None
