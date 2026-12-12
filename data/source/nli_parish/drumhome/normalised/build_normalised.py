#!/usr/bin/env python3
"""Build the normalised Drumhome files from the raw files (stage 2).

Usage (from the repo root):
    python data/source/nli_parish/drumhome/normalised/build_normalised.py
    python data/source/nli_parish/drumhome/normalised/build_normalised.py --check

Inputs:  ../raw/drumhome_baptisms_raw.csv, ../raw/drumhome_marriages_raw.csv
Outputs: drumhome_baptisms_normalised.csv, drumhome_marriages_normalised.csv

This stage only reads the reading string into columns and puts each written place through the shared matcher
(tools/place_match.py, civil parish 785 settling shared names). It changes no name: Latin forenames and surnames stay as
the clerk wrote them, because no given name variant or surname grouping has been agreed for this register yet. A residence
that the matcher does not know stays as written with no Logainm ID, and a mark of doubt ([?]) is taken out of the value
and the field named in `doubtful_fields`, so nothing is blanked or lost. An annotation inside a value ([torn],
[illegible], [blank], [not read] or [struck: text]) is also taken out of every field and kept in `annotations` as
`field:kind`, or `field:struck=text` (so "Hugo [illegible] P.P." gives the priest "Hugo P.P." and `priest:illegible`).
Other bracketed notes (a blot, faint writing, a later note) stay in the free-text remark and impediment as written. A resolved row is read from its
`resolved_reading`, any other from `reading_1`.

The marriage parents' residences (PR:) are read into columns, because the stories attach a marriage to a townland by the
couple's or their parents' residence (docs/TOWNLAND_STORY_SPEC.md). The parents' names (Par:) and the banns note (Banns:)
are not read into columns: those markers await the user's confirmation (SCHEMA.md). The raw file keeps them.

Deterministic. Never edit the outputs by hand; change the raw files and rebuild. --check rebuilds in memory and fails
if the committed outputs differ.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE.parent / "raw"
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT / "tools"))
import importlib.util  # noqa: E402
import place_match  # noqa: E402


def _load(name: str, path: Path):
    """Load a module by path under its own name, so the two registers' builders (both build_normalised.py) never clash."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# The Tawnawilly builder's date, name and file helpers are shared.
taw = _load("tawnawilly_build_normalised", ROOT / "data/source/nli_parish/tawnawilly/normalised/build_normalised.py")

BAPTISM_COLS = ["row_id", "page", "record_no", "date_iso", "birth_date_iso", "child_forename", "child_surname",
                "father_forename", "father_surname", "mother_forename", "mother_surname", "residence_as_written",
                "townland", "townland_status", "logainm_id", "sponsor1", "sponsor2", "sponsor3", "sponsor4",
                "baptiser", "remark", "raw_status", "doubtful_fields", "annotations"]
MARRIAGE_COLS = ["row_id", "page", "record_no", "date_iso", "groom_forename", "groom_surname", "bride_forename",
                 "bride_surname", "groom_residence_as_written", "groom_townland", "groom_logainm_id",
                 "bride_residence_as_written", "bride_townland", "bride_logainm_id", "groom_parents_residence_as_written",
                 "groom_parents_townland", "groom_parents_logainm_id", "bride_parents_residence_as_written",
                 "bride_parents_townland", "bride_parents_logainm_id", "impediment", "witness1",
                 "witness2", "witness3", "priest", "remark", "raw_status", "doubtful_fields", "annotations"]
PARISH = place_match.townland_ids(civil_parish_id=place_match.REGISTER_PARISH["drumhome"])
HELD, ALIASES = place_match.townlands(), place_match.aliases()
# An annotation the transcriber put inside a value: [torn], [illegible], [blank], [not read] or [struck: text].
ANNOTATION = re.compile(r"\[(torn|illegible|blank|not read)\]|\[struck:\s*([^\]]*)\]")


class Row:
    """The fields of one row, with the marks of doubt and the annotations taken out of the values and remembered."""
    def __init__(self):
        self.doubt = []
        self.notes = []

    def text(self, field: str, value: str) -> str:
        value = value.strip()
        if "[?]" in value:
            self.doubt.append(field)
            value = value.replace("[?]", "").strip()

        def note(m):
            self.notes.append(f"{field}:struck={m.group(2).strip()}" if m.group(2) is not None else f"{field}:{m.group(1)}")
            return " "
        return " ".join(ANNOTATION.sub(note, value).split())

    def date(self, field: str, value: str) -> str:
        value = self.text(field, value)
        try:
            return taw.parse_date(value)
        except ValueError:
            if value:
                self.doubt.append(field)
            return ""


def reading(raw: dict) -> str:
    return (raw["resolved_reading"] if raw["status"] == "resolved" and raw["resolved_reading"].strip()
            else raw["reading_1"])


def parts(text: str) -> tuple[list[str], dict[str, str]]:
    """The untagged parts in order, and the tagged ones by tag (B, F, M, S, R, Imp, W, WR, Par, PR, Banns, Rem)."""
    plain, tagged = [], {}
    for p in (x.strip() for x in text.split(" | ")):
        m = re.match(r"(B|F|M|S|R|Imp|W|WR|Par|PR|Rem|Banns):\s*(.*)$", p, re.S)
        if m:
            tagged[m.group(1)] = m.group(2)
        else:
            plain.append(p)
    return plain, tagged


def people(row: Row, field: str, text: str) -> tuple[str, str]:
    """(forename, surname). One word left once an annotation is taken out is a surname if the annotation came first
    ([torn] Trower), otherwise a forename (Brigida [struck: Torrens], Michael [blank])."""
    surname_only = bool(ANNOTATION.match(text.strip().replace("[?]", "")))
    fore, sur = taw.split_name(row.text(field, text))
    return ("", fore) if surname_only and fore and not sur else (fore, sur)


def place(row: Row, field: str, text: str) -> tuple[str, str, str, str]:
    """(as written, townland, status, logainm_id). A place the matcher does not know keeps its written form.
    `text` is read first by the caller when it came out of a list, so only a single residence is cleaned here."""
    written = text if field is None else row.text(field, text)
    if not written:
        return "", "", "", ""
    lid, name, how = place_match.resolve(written, HELD, ALIASES, prefer=PARISH)
    if lid:
        return written, name, "exact" if how == "exact" else "alias", lid
    return written, "", how, ""


def listed(row: Row, fields: list[str], text: str) -> list[str]:
    """The values of a ';' list, one per field name given, so doubt and annotations name the place in the list."""
    values = text.split(";") if text.strip() else []
    if len(values) > len(fields):
        raise ValueError(f"{fields[0]}: {len(values)} values, the file holds {len(fields)}: {text!r}")
    return [row.text(f, v) for f, v in zip(fields, values)] + [""] * (len(fields) - len(values))


def build_baptism(raw: dict) -> dict:
    row = Row()
    plain, tag = parts(reading(raw))
    date, name, residence, baptiser = (plain + [""] * 4)[:4]
    child = people(row, "child", name)
    father, mother = people(row, "father", tag.get("F", "")), people(row, "mother", tag.get("M", ""))
    where, townland, status, lid = place(row, "residence", residence)
    s = listed(row, ["sponsor1", "sponsor2", "sponsor3", "sponsor4"], tag.get("S", ""))
    return {"row_id": raw["row_id"], "page": raw["page"], "record_no": raw["record_no"],
            "date_iso": row.date("date", date), "birth_date_iso": row.date("birth_date", tag.get("B", "")),
            "child_forename": child[0], "child_surname": child[1],
            "father_forename": father[0], "father_surname": father[1],
            "mother_forename": mother[0], "mother_surname": mother[1],
            "residence_as_written": where, "townland": townland, "townland_status": status, "logainm_id": lid,
            "sponsor1": s[0], "sponsor2": s[1], "sponsor3": s[2], "sponsor4": s[3],
            "baptiser": row.text("baptiser", baptiser), "remark": row.text("remark", tag.get("Rem", "")),
            "raw_status": raw["status"], "doubtful_fields": ";".join(dict.fromkeys(row.doubt)), "annotations": ";".join(row.notes)}


def build_marriage(raw: dict) -> dict:
    row = Row()
    plain, tag = parts(reading(raw))
    date, pair, priest = (plain + [""] * 3)[:3]
    groom, _x, bride = pair.partition(" x ")
    g, b = people(row, "groom", groom), people(row, "bride", bride)
    res = listed(row, ["groom_residence", "bride_residence"], tag.get("R", ""))
    gp, bp = place(row, None, res[0]), place(row, None, res[1])
    pres = listed(row, ["groom_parents_residence", "bride_parents_residence"], tag.get("PR", ""))
    gpp, bpp = place(row, None, pres[0]), place(row, None, pres[1])
    w = listed(row, ["witness1", "witness2", "witness3"], tag.get("W", ""))
    return {"row_id": raw["row_id"], "page": raw["page"], "record_no": raw["record_no"],
            "date_iso": row.date("date", date),
            "groom_forename": g[0], "groom_surname": g[1], "bride_forename": b[0], "bride_surname": b[1],
            "groom_residence_as_written": gp[0], "groom_townland": gp[1], "groom_logainm_id": gp[3],
            "bride_residence_as_written": bp[0], "bride_townland": bp[1], "bride_logainm_id": bp[3],
            "groom_parents_residence_as_written": gpp[0], "groom_parents_townland": gpp[1], "groom_parents_logainm_id": gpp[3],
            "bride_parents_residence_as_written": bpp[0], "bride_parents_townland": bpp[1], "bride_parents_logainm_id": bpp[3],
            "impediment": row.text("impediment", tag.get("Imp", "")),
            "witness1": w[0], "witness2": w[1], "witness3": w[2],
            "priest": row.text("priest", priest), "remark": row.text("remark", tag.get("Rem", "")),
            "raw_status": raw["status"], "doubtful_fields": ";".join(dict.fromkeys(row.doubt)), "annotations": ";".join(row.notes)}


def build(raw_dir: Path = RAW) -> dict[str, str]:
    b = [build_baptism(r) for r in taw.read_csv(raw_dir / "drumhome_baptisms_raw.csv")]
    m = [build_marriage(r) for r in taw.read_csv(raw_dir / "drumhome_marriages_raw.csv")]
    return {"drumhome_baptisms_normalised.csv": taw.render_csv(BAPTISM_COLS, b),
            "drumhome_marriages_normalised.csv": taw.render_csv(MARRIAGE_COLS, m)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="fail if the committed outputs differ from a rebuild")
    args = ap.parse_args(argv)
    outputs = build()
    if args.check:
        stale = [n for n, text in outputs.items()
                 if not (HERE / n).is_file() or (HERE / n).read_text(encoding="utf-8") != text]
        if stale:
            print("stale, rebuild: " + ", ".join(stale))
            return 1
        print("drumhome normalised: up to date")
        return 0
    for name, text in outputs.items():
        (HERE / name).write_text(text, encoding="utf-8", newline="")
        print(f"wrote {name}: {text.count(chr(10)) - 1} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
