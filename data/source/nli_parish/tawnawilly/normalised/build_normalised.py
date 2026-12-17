#!/usr/bin/env python3
"""Build the normalised Tawnawilly files from the raw files (stage 2).

Usage (from the repo root):
    python data/source/nli_parish/tawnawilly/normalised/build_normalised.py
    python data/source/nli_parish/tawnawilly/normalised/build_normalised.py --check

Inputs:  ../raw/*.csv, rules.csv, overrides.csv
Outputs: tawnawilly_baptisms_normalised.csv, tawnawilly_marriages_normalised.csv

Surnames are kept as transcribed. Which surnames are one family is the shared dictionary's decision
(data/reference/surname_variants.csv), applied where the register is read, so rules.csv holds no surname rows.
Places are resolved by tools/place_match.py with the register's civil parish settling shared names.

Deterministic: the same inputs always give the same output. Never edit the
outputs by hand; change the raw files, rules.csv or overrides.csv and rebuild.
--check rebuilds in memory and fails if the committed outputs differ.
"""
from __future__ import annotations

import argparse
import csv
import difflib
import io
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE.parent / "raw"
sys.path.insert(0, str(HERE.parents[4] / "tools"))
import place_match  # noqa: E402

MONTHS = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
BAPTISM_COLS = ["row_id", "page", "record_no", "date_iso", "child_forename", "father_forename",
                "father_surname", "mother_forename", "mother_surname", "townland", "townland_status", "townland_as_written", "logainm_id",
                "sponsor1", "sponsor2", "sponsor3", "sponsor4", "priest", "raw_status", "confidence", "open_points",
                "rules_applied"]
MARRIAGE_COLS = ["row_id", "page", "record_no", "date_iso", "groom_forename", "groom_surname",
                 "bride_forename", "bride_surname", "witness1", "witness2", "priest", "raw_status",
                 "confidence", "rules_applied"]
CONF_ORDER = {"certain": 3, "probable": 2, "possible": 1}


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def render_csv(cols: list[str], rows: list[dict]) -> str:
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=cols, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def split_name(text: str) -> tuple[str, str]:
    """Forename(s) and surname from a name as written. The surname is the last word,
    or the word before a trailing bracket and everything after it."""
    text = text.strip()
    if not text:
        return "", ""
    words = text.split()
    if len(words) == 1:
        return text, ""
    if "(" in text:
        idx = next(i for i, w in enumerate(words) if "(" in w)
        if idx >= 1:
            return " ".join(words[: idx - 1]), " ".join(words[idx - 1:])
    return " ".join(words[:-1]), words[-1]


def parse_date(text: str) -> str:
    text = text.strip()
    if not text:
        return ""
    m = re.fullmatch(r"(\d{1,2}) ([A-Z][a-z]{2}) (\d{4})", text)
    if m:
        return f"{m.group(3)}-{MONTHS[m.group(2)]:02d}-{int(m.group(1)):02d}"
    m = re.fullmatch(r"([A-Z][a-z]{2}) (\d{4})", text)
    if m:
        return f"{m.group(2)}-{MONTHS[m.group(1)]:02d}"
    raise ValueError(f"Unrecognised date: {text!r}")


class Rules:
    def __init__(self, rows: list[dict]):
        self.held, self.aliases = place_match.townlands(), place_match.aliases()
        self.maps: dict[str, dict[str, dict]] = {"forename": {}, "townland": {}, "settlement": {}}
        self.towns = {r["logainm_id"] for r in place_match.read_csv(place_match.PLACES) if r.get("place_type") == "town"}
        self.parish = place_match.townland_ids(civil_parish_id=place_match.REGISTER_PARISH["tawnawilly"])
        for r in rows:
            self.maps[r["kind"]][r["as_written"]] = r

    def forename(self, text: str, used: list[str], field: str) -> str:
        if not text:
            return ""
        table = self.maps["forename"]
        if text in table:
            new = table[text]["normalised"]
        else:
            new = " ".join(table[w]["normalised"] if w in table else w for w in text.split())
        if new != text:
            used.append(f"{field}: {text} > {new}")
        return new

    def place_id(self, text: str) -> str:
        """The Logainm ID a written place resolves to in this register's parish, or ''."""
        row = self.maps["townland"].get(text)
        return place_match.resolve(row["normalised"] if row and row["normalised"] else text,
                                   self.held, self.aliases, prefer=self.parish)[0]

    def townland(self, text: str, used: list[str]) -> tuple[str, str, str]:
        """(townland, status, logainm_id). A judgement in rules.csv comes first, then the shared place matcher.
        A written place that neither knows is kept as written, never blanked."""
        if not text:
            return "", "", ""
        row = self.maps["townland"].get(text)
        lid, name, how = place_match.resolve(row["normalised"] if row and row["normalised"] else text,
                                             self.held, self.aliases, prefer=self.parish)
        if row and row["normalised"]:
            new, status = row["normalised"], row["status"]
        elif lid:
            new, status = name, "dictionary" if how == "exact" else "verified"
        else:
            new, status = text, row["status"] if row else "unmapped"
        if not lid and new in self.maps["settlement"]:
            # a town or village with records of its own (settlements/<slug>/): its Logainm town ID, from rules.csv
            town = self.maps["settlement"][new]["normalised"]
            lid = town if town in self.towns else ""
        if new != text:
            used.append(f"townland: {text} > {new}")
        return new, status, lid


def full_name(rules: Rules, text: str, used: list[str], field: str) -> str:
    fore, sur = split_name(text)
    fore = rules.forename(fore, used, field)
    sur = sur
    return " ".join(x for x in (fore, sur) if x)


def _letters(text: str) -> str:
    return re.sub(r"[^a-z]", "", text.casefold())


def _same_surname(a: str, b: str) -> bool:
    """The same surname, or a spelling of it the shared dictionary puts in one family, or a plain plural."""
    ka, kb = _letters(a), _letters(b)
    if ka == kb or ka + "s" == kb or kb + "s" == ka:
        return True
    import variants_reference
    return bool(ka and kb and any({ka, kb} <= {_letters(s) for s in r["spellings"]} for r in variants_reference.load()))


DITTO = {'"', "do", "do.", "ditto"}


def _close(a: str, b: str) -> bool:
    """The same word allowing for how a clerk's hand spells it (Goladoo and Goladoogh)."""
    return difflib.SequenceMatcher(None, _letters(a), _letters(b)).ratio() >= 0.8


def _date_parts(text: str) -> tuple[str, str]:
    """(day, month) as far as a reading gives them: '13 Oct 1873', '13th', 'Feb. 8.'."""
    day = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\b", text)
    month = re.search(r"\b(" + "|".join(MONTHS) + r")", text, re.I)
    return (day.group(1) if day else ""), (month.group(1).title() if month else "")


def _entry(reading: str) -> dict | None:
    parts = [p.strip() for p in reading.split(" | ")]
    if len(parts) != 7:
        return None
    sponsors = [s.strip() for s in re.sub(r"^S:\s*", "", parts[5]).split(";") if s.strip()]
    return {"date": parts[0], "child": parts[1], "father": re.sub(r"^F:\s*", "", parts[2]),
            "mother": re.sub(r"^M:\s*", "", parts[3]), "place": parts[4], "sponsors": sponsors}


NOTE_POINT = re.compile(r"([^,;()]+?)\s*\(([^()]+?) or ([^()]+?)\)")


def open_points(raw: dict, rules: Rules) -> list[dict]:
    """The details of a disputed entry that its readings leave open, each as {"what", "a", "b"}: a is the
    primary reading (the one the normalised row uses), b the other. A person's note listing what is "Open:" is
    used as written; otherwise the two readings are compared field by field. Abbreviations are expanded by the
    forename rules and surnames compared through the shared dictionary, so only real differences are listed."""
    if raw["status"] != "disputed":
        return []
    note = raw.get("resolution_note", "")
    if "Open:" in note:
        points = [{"what": m.group(1).strip(), "a": m.group(2).strip(), "b": m.group(3).strip()}
                  for m in NOTE_POINT.finditer(note.split("Open:", 1)[1])]
        if points:
            return points
    one, two = _entry(raw["reading_1"]), _entry(raw["reading_2"])
    if not one or not two:
        return []
    fore = lambda text: _letters(rules.forename(text, [], ""))
    differ = lambda a, b: fore(a) != fore(b) and not _close(fore(a), fore(b))
    out = []
    (d1, m1), (d2, m2) = _date_parts(one["date"]), _date_parts(two["date"])
    if d1 and d2 and d1 != d2:
        out.append({"what": "day", "a": d1, "b": d2})
    if m1 and m2 and m1 != m2:
        out.append({"what": "month", "a": m1, "b": m2})
    if differ(one["child"], two["child"]):
        out.append({"what": "child's first name", "a": one["child"], "b": two["child"]})
    for who in ("father", "mother"):
        (f1, s1), (f2, s2) = split_name(one[who]), split_name(two[who])
        if f1 and f2 and differ(f1, f2):
            out.append({"what": f"{who}'s first name", "a": f1, "b": f2})
        if s1 and s2 and s2.casefold() not in DITTO and not _same_surname(s1, s2) and not _close(s1, s2):
            out.append({"what": f"{who}'s surname", "a": s1, "b": s2})
    p1, p2 = one["place"].rstrip("?[] "), two["place"].rstrip("?[] ")
    i1, i2 = rules.place_id(p1), rules.place_id(p2)
    if (i1 != i2) if (i1 and i2) else not _close(p1, p2):
        out.append({"what": "place", "a": p1, "b": p2})
    names = lambda e: [split_name(s)[0] for s in e["sponsors"]]
    n1, n2 = names(one), names(two)
    out += [{"what": "sponsor's first name", "a": a, "b": b} for a, b in zip(n1, n2) if differ(a, b)]
    return out


def build_baptism(raw: dict, rules: Rules) -> tuple[dict, dict]:
    text = raw["resolved_reading"] or raw["reading_1"]
    parts = [p.strip() for p in text.split(" | ")]
    if len(parts) != 7:
        raise ValueError(f"{raw['row_id']}: expected 7 parts, found {len(parts)}")
    date, child, father, mother, town, sponsors, priest = parts
    father = re.sub(r"^F:\s*", "", father)
    mother = re.sub(r"^M:\s*", "", mother)
    sponsors = [s.strip() for s in re.sub(r"^S:\s*", "", sponsors).split(";")]
    used: list[str] = []
    ff, fs = split_name(father)
    mf, ms = split_name(mother)
    townland, tstatus, place_id = rules.townland(town.strip(), used)
    out = {
        "row_id": raw["row_id"], "page": raw["page"], "record_no": raw["record_no"],
        "date_iso": parse_date(date),
        "child_forename": rules.forename(child, used, "child_forename"),
        "father_forename": rules.forename(ff, used, "father_forename"),
        "father_surname": fs,
        "mother_forename": rules.forename(mf, used, "mother_forename"),
        "mother_surname": ms,
        "townland": townland, "townland_status": tstatus,
        "townland_as_written": town.strip(), "logainm_id": place_id,
        "priest": priest, "raw_status": raw["status"], "confidence": "",
        "open_points": json.dumps(open_points(raw, rules), ensure_ascii=False) if raw["status"] == "disputed" else "",
    }
    for i in range(4):
        out[f"sponsor{i + 1}"] = full_name(rules, sponsors[i], used, f"sponsor{i + 1}") if i < len(sponsors) else ""
    return out, {"used": used}


def build_marriage(raw: dict, rules: Rules) -> tuple[dict, dict]:
    text = raw["resolved_reading"] or raw["reading_1"]
    parts = [p.strip() for p in text.split(" | ")]
    if len(parts) != 4:
        raise ValueError(f"{raw['row_id']}: expected 4 parts, found {len(parts)}")
    date, couple, witnesses, priest = parts
    groom, _, bride = couple.partition(" x ")
    witnesses = [w.strip() for w in re.sub(r"^W:\s*", "", witnesses).split(";")]
    used: list[str] = []
    gf, gs = split_name(groom)
    bf, bs = split_name(bride)
    out = {
        "row_id": raw["row_id"], "page": raw["page"], "record_no": raw["record_no"],
        "date_iso": parse_date(date),
        "groom_forename": rules.forename(gf, used, "groom_forename"),
        "groom_surname": gs,
        "bride_forename": rules.forename(bf, used, "bride_forename"),
        "bride_surname": bs,
        "priest": priest, "raw_status": raw["status"], "confidence": "",
    }
    for i in range(2):
        out[f"witness{i + 1}"] = full_name(rules, witnesses[i], used, f"witness{i + 1}") if i < len(witnesses) else ""
    return out, {"used": used}


def apply_overrides(row: dict, meta: dict, overrides: list[dict]) -> None:
    conf = []
    for o in overrides:
        if o["row_id"] != row["row_id"]:
            continue
        field = o["field"]
        if field not in row:
            raise ValueError(f"Override for unknown field {field} on {row['row_id']}")
        meta["used"].append(f"override {field}: {row[field]} > {o['value']}")
        row[field] = o["value"]
        if o["confidence"]:
            conf.append(o["confidence"])
    if conf:
        row["confidence"] = min(conf, key=lambda c: CONF_ORDER[c])


def build(kind: str) -> str:
    rules = Rules(read_csv(HERE / "rules.csv"))
    overrides = read_csv(HERE / "overrides.csv")
    by_row: dict[str, list[dict]] = {}
    for o in overrides:
        by_row.setdefault(o["row_id"], []).append(o)
    raws = read_csv(RAW / f"tawnawilly_{kind}_raw.csv")
    cols = BAPTISM_COLS if kind == "baptisms" else MARRIAGE_COLS
    builder = build_baptism if kind == "baptisms" else build_marriage
    rows = []
    for raw in raws:
        row, meta = builder(raw, rules)
        apply_overrides(row, meta, by_row.get(raw["row_id"], []))
        row["rules_applied"] = "; ".join(meta["used"])
        rows.append(row)
    return render_csv(cols, rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if committed outputs differ from a rebuild")
    args = parser.parse_args()
    status = 0
    for kind in ("baptisms", "marriages"):
        target = HERE / f"tawnawilly_{kind}_normalised.csv"
        text = build(kind)
        if args.check:
            if not target.is_file() or target.read_text(encoding="utf-8") != text:
                print(f"OUT OF DATE: {target.name} (run build_normalised.py)", file=sys.stderr)
                status = 1
        else:
            target.write_text(text, encoding="utf-8", newline="")
            print(f"wrote {target.name}: {text.count(chr(10)) - 1} rows")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
