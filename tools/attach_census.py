#!/usr/bin/env python3
"""
Attach census returns to townland cases, for every DED that is in the place layer.

Usage:
    python tools/attach_census.py

Inputs:
    data/source/census/<year>_<DED>.csv or <DED>_<year>.csv for 1901, 1911 and 1926
        (for example 1901_Clogher.csv and Tullynaught_1901.csv)
    data/processed/places/places.csv
    data/processed/places/townland_cases.csv   (python tools/create_townland_cases.py)

Outputs, per matched case:
    townlands/<case>/records/census.json         census rows, as transcribed
    townlands/<case>/records/census_match.json   how the rows were matched
Output for the whole run:
    data/processed/places/census_spelling_review.csv   (one file, a ded column per row)

Each DED is handled on its own, against the townlands of that DED only. A DED whose
census files are present but whose townlands are not in the place layer yet (WP3) is
skipped with a notice and attached to nothing. Its review rows, if any, are kept.

Matching rule. The shared place matcher (tools/place_match.py) resolves each census
townland string with the DED's own townlands as the only candidates. Names are
compared ignoring case, accents and extra whitespace (a stricter key than the register and civil sources use, so
the matches the user reviewed do not change). In this order a string
is attached when it is:
  1. the name of one townland of the DED (method exact_name; matched by name only,
     so it is listed as "proposed" in census_match.json, never as confirmed);
  2. a spelling accepted in the case's townland.json, or accepted by the user in
     the review CSV;
  3. a spelling agreed in data/reference/place_aliases.csv for a townland of the
     DED (method reference_alias, status "alias").
A name shared by two townlands of the DED is left "ambiguous". Any other spelling
(Collinboy, Druminin, Finny Cahill and so on) is attached to nothing and listed in
the review CSV for the user to decide. To accept a spelling, set its status to
accepted and fill accepted_logainm_id, then run this script again. Decisions made
in the review CSV are never overwritten, and a rejected row beats an alias.

Every case is handled the same way, including the two original studies
(Clogher and Cullionboy). Researcher corrections in records/corrections.json
are applied to the rows, and a spelling already accepted in a case's
townland.json (for example Collinboy for Cullionboy) counts as accepted.

Safety.
- A census.json that this script did not write is replaced only if the rows it
  would write are identical to it (ignoring the added "ref" field). Anything
  else is left untouched and reported, so authored work is never overwritten.
- A townland with no return in any year gets a census_match.json saying it was
  checked, so a page can tell "no return found" from "not yet looked at".
- Census returns are published by their custodian (National Archives) and have
  already passed its privacy review, so rows are not withheld here. The one
  guard kept is that no census year after 1926 is ever attached. tools/validate.py
  enforces the same limit on the source files.
- The original CSV files are only read.
"""

import ast
import csv
import difflib
import json
import re
import sys
import unicodedata
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import census_ded_names  # noqa: E402
import place_match  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PLACES_CSV = ROOT / "data" / "processed" / "places" / "places.csv"
CASES_CSV = ROOT / "data" / "processed" / "places" / "townland_cases.csv"
REVIEW_CSV = ROOT / "data" / "processed" / "places" / "census_spelling_review.csv"
CENSUS_DIR = ROOT / "data" / "source" / "census"

YEARS = (1901, 1911, 1926)
GENERATED_MARKER = "donegal-townlands.attach_census"
MAX_PUBLISHED_CENSUS = 1926

REVIEW_FIELDS = [
    "ded",
    "census_year",
    "census_spelling",
    "rows",
    "status",
    "accepted_logainm_id",
    "similar_places_not_confirmed",
    "reviewer_note",
]
HUMAN_STATUSES = {"accepted", "rejected"}


def fail(message):
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def normalise_name(value):
    """For comparison only. Never alters a recorded spelling."""
    value = unicodedata.normalize("NFKD", value or "")
    value = "".join(c for c in value if not unicodedata.combining(c))
    return " ".join(value.casefold().split())


def read_csv(path):
    if not path.is_file():
        fail(f"File not found: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def num(value):
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def first_image_id(images):
    """First image ID in the 1901 and 1911 images field, or empty."""
    try:
        items = ast.literal_eval(images or "[]")
        return items[0]["id"]
    except (ValueError, SyntaxError, IndexError, KeyError, TypeError):
        return ""


def row_1901_1911(x):
    return {
        "h": num(x.get("house_number")),
        "s": x.get("surname", ""),
        "f": x.get("firstname", ""),
        "a": num(x.get("age")),
        "x": x.get("sex", ""),
        "r": x.get("relation_to_head_updated", ""),
        "m": x.get("marriage_status", ""),
        "o": x.get("occupation_updated", ""),
        "i": 1 if "Irish" in (x.get("language_updated") or "") else 0,
        "ref": first_image_id(x.get("images")),
    }


def row_1926(x):
    form = (x.get("aform_name") or "").split("_")
    house = form[3] if len(form) > 3 else ""
    children = x.get("children_living") or ""
    marriage = x.get("updated_marriage") or (
        f"{children} children living" if children.isdigit() else ""
    )
    return {
        "h": house,
        "fo": house,
        "s": x.get("surname", ""),
        "f": x.get("first_name", ""),
        "a": num(x.get("updated_age")),
        "x": x.get("updated_sex", ""),
        "r": x.get("updated_relationship_to_head") or x.get("relationship_to_head", ""),
        "m": marriage,
        "o": "",
        "i": 1 if "Irish" in (x.get("updated_irish_language") or "") else 0,
        "ref": x.get("aform_name", ""),
    }


def build_row(year, raw):
    return row_1926(raw) if year == 1926 else row_1901_1911(raw)


def read_corrections(case_dir):
    """Researcher corrections: {year: [{match, set, reason}]}. Never changed here."""
    path = case_dir / "records" / "corrections.json"
    if not path.is_file():
        return {}
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def apply_corrections(rows_by_year, corrections):
    """Apply corrections in place. Returns a record of what each one changed."""
    applied = []
    for year, rules in corrections.items():
        for rule in rules:
            hit = [z for z in rows_by_year.get(str(year), [])
                   if all(z.get(k) == v for k, v in rule["match"].items())]
            for z in hit:
                z.update(rule["set"])
            applied.append({"year": str(year), "match": rule["match"],
                            "set": rule["set"], "reason": rule["reason"],
                            "rows": len(hit)})
    return applied


def without_ref(rows_by_year):
    return {y: [{k: v for k, v in r.items() if k != "ref"} for r in rows]
            for y, rows in rows_by_year.items()}


def read_case_index():
    return {r["logainm_id"]: r["case_path"] for r in read_csv(CASES_CSV)}


def read_review():
    if not REVIEW_CSV.is_file():
        return {}
    with REVIEW_CSV.open("r", encoding="utf-8", newline="") as handle:
        return {
            (r["ded"], r["census_year"], r["census_spelling"]): r
            for r in csv.DictReader(handle)
        }


def accepted_in_case(places, index):
    """(year, normalised spelling) -> logainm_id, from existing townland.json."""
    accepted = {}
    for place in places:
        case_path = index.get(place["logainm_id"])
        meta_path = ROOT / case_path / "townland.json" if case_path else None
        if not meta_path or not meta_path.is_file():
            continue
        with meta_path.open("r", encoding="utf-8") as handle:
            spellings = json.load(handle).get("census_spelling", {})
        for year, spelling in spellings.items():
            accepted[(str(year), normalise_name(spelling))] = place["logainm_id"]
    return accepted


def write_json(path, data, compact=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    if compact:
        text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    else:
        text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    path.write_text(text, encoding="utf-8")


def discover_deds():
    """{DED name: {year: path}} from the census files present.

    Two file names are in use: <year>_<DED>.csv (Clogher) and <DED>_<year>.csv."""
    found = {}
    for path in sorted(CENSUS_DIR.glob("*.csv")):
        m = re.fullmatch(r"(\d{4})_(.+)\.csv", path.name) or re.fullmatch(r"(.+)_(\d{4})\.csv", path.name)
        if not m:
            continue
        year, ded = (m[1], m[2]) if m[1].isdigit() else (m[2], m[1])
        if int(year) in YEARS:
            found.setdefault(ded, {})[int(year)] = path
    return found


def register_ded_ids(ded, places_all):
    """The register DED IDs a census file's DED name stands for.

    One DED of that name, or every register DED that NAI holds under that one name (NAI's Ballintra
    for Ballintra (Ballyshannon) and Ballintra (Donegal)); rows are then placed by their townland."""
    ids = [r["logainm_id"] for r in places_all if r["place_type"] == "ded" and r["name_en"] == ded]
    if len(ids) == 1:
        return ids
    if ids:
        return []
    known = {r["logainm_id"] for r in places_all if r["place_type"] == "ded"}
    shared = [r["ded_id"] for r in census_ded_names.sharing(ded)]
    return shared if shared and all(i in known for i in shared) else []


def row_in_ded(raw, ded, ded_ids, year):
    """False for a row that belongs to another DED.

    NAI's search for a DED name is a substring match, so the Clogher files also hold the Magheraclogher DED. A
    file shared by several register DEDs (Ballintra) keeps every row: NAI may divide it into parts in a year
    (Ballintra Rural and Ballintra Town in 1926), and rows are placed by townland."""
    row_ded = (raw.get("ded") or "").strip()
    if len(ded_ids) != 1 or not row_ded:
        return True
    return row_ded.casefold() in {ded.casefold(), census_ded_names.nai_name(ded, year).casefold()}


def attach_ded(ded, files, places_all, index, review_old, alias_rows=None):
    """Attach one DED. Returns (review_rows, counts)."""
    alias_rows = place_match.aliases() if alias_rows is None else alias_rows
    ded_ids = register_ded_ids(ded, places_all)
    if not ded_ids:
        print(f"SKIPPED {ded} DED: expected exactly one DED of that name in places.csv, "
              f"or DEDs that NAI holds under that one name. Its townlands need adding to the place layer first (WP3).")
        return None
    places = [r for r in places_all
              if r["place_type"] == "townland" and r["ded_id"] in ded_ids]
    if not places:
        print(f"SKIPPED {ded} DED: no townlands of this DED in places.csv yet (WP3).")
        return None
    by_id = {p["logainm_id"]: p for p in places}

    missing = [p["name_en"] for p in places if p["logainm_id"] not in index]
    if missing:
        fail("No case for: " + ", ".join(missing)
             + ". Run python tools/create_townland_cases.py first.")

    # Census matching compares case, accents and whitespace only, as the user's reviewed decisions were made under.
    held, scope = place_match.townlands(keyer=normalise_name, rows=places), set(by_id)
    alias_by_name = {normalise_name(r["alias"]): r for r in alias_rows.values()}

    accepted_case = accepted_in_case(places, index)

    matches = {}      # logainm_id -> year -> {"rows": [...], "spellings": [...]}
    review_rows = []

    for year in YEARS:
        if year not in files:
            print(f"note: {ded} DED has no {year} file")
            continue
        by_spelling = {}
        for raw in read_csv(files[year]):
            if not row_in_ded(raw, ded, ded_ids, year):
                continue  # another DED's row: attached to nothing here
            by_spelling.setdefault(raw.get("townland", ""), []).append(raw)

        for spelling, raws in sorted(by_spelling.items()):
            key = normalise_name(spelling)
            old = review_old.get((ded, str(year), spelling))
            target, method, status = None, None, "unreviewed"

            shared_id, _name, shared = place_match.resolve(spelling, held, alias_by_name, scope=scope, keyer=normalise_name)
            if shared == "exact":
                target, method = shared_id, "exact_name"
            elif shared == "ambiguous":
                status = "ambiguous"
            elif (str(year), key) in accepted_case:
                target, method = accepted_case[(str(year), key)], "case_spelling"
                status = "accepted_in_case"
            elif old and old["status"] == "accepted" and old["accepted_logainm_id"] in by_id:
                target, method, status = old["accepted_logainm_id"], "reviewed_variant", "accepted"
            elif old and old["status"] in HUMAN_STATUSES:
                status = old["status"]
            elif shared == "alias":
                target, method, status = shared_id, "reference_alias", "alias"

            if target:
                slot = matches.setdefault(target, {}).setdefault(
                    year, {"rows": [], "spellings": []})
                slot["spellings"].append({"spelling": spelling, "method": method, "rows": len(raws)})
                for raw in raws:
                    slot["rows"].append(build_row(year, raw))

            if method != "exact_name":
                names = [p["name_en"] for p in places]
                similar = difflib.get_close_matches(spelling, names, n=3, cutoff=0.75)
                review_rows.append({
                    "ded": ded,
                    "census_year": year,
                    "census_spelling": spelling,
                    "rows": len(raws),
                    "status": status,
                    "accepted_logainm_id": (old or {}).get("accepted_logainm_id", "")
                    if status in HUMAN_STATUSES else (target or ""),
                    "similar_places_not_confirmed": "; ".join(similar),
                    "reviewer_note": (old or {}).get("reviewer_note", ""),
                })

    pending = [r for r in review_rows if r["status"] in ("unreviewed", "ambiguous")]
    attached = skipped_authored = checked_none = 0
    for logainm_id in sorted(by_id):
        years = matches.get(logainm_id)
        case_dir = ROOT / index[logainm_id]
        census_path = case_dir / "records" / "census.json"
        match_path = case_dir / "records" / "census_match.json"
        name = by_id[logainm_id]["name_en"]

        mine = False
        if match_path.is_file():
            with match_path.open("r", encoding="utf-8") as handle:
                mine = json.load(handle).get("_generated_by") == GENERATED_MARKER

        if not years:
            if census_path.is_file() or (match_path.is_file() and not mine):
                continue
            write_json(match_path, {
                "_generated_by": GENERATED_MARKER,
                "status": "checked",
                "ded": ded,
                "years": {},
                "note": (
                    f"No return for this townland appears in the {ded} "
                    "electoral division census files for "
                    + ", ".join(str(y) for y in YEARS) + "."
                    + (" Some spellings are still awaiting review."
                       if pending else " Every spelling in those files was reviewed."))
            })
            checked_none += 1
            print(f"checked, no return: {name} ({logainm_id})")
            continue

        rows = {str(y): years[y]["rows"] for y in sorted(years)}
        if "1926" in rows:
            rows["1926"].sort(key=lambda z: z["fo"])
        applied = apply_corrections(rows, read_corrections(case_dir))

        if census_path.is_file() and not mine:
            with census_path.open("r", encoding="utf-8") as handle:
                existing = json.load(handle)
            if existing != without_ref(rows):
                skipped_authored += 1
                print(f"authored census differs, untouched: {name} ({logainm_id})")
                continue

        write_json(census_path, rows, compact=True)
        methods = {sp["method"] for y in years.values() for sp in y["spellings"]}
        exact = "exact_name" in methods
        reviewed = bool(methods & {"reviewed_variant", "case_spelling", "reference_alias"})
        write_json(match_path, {
            "_generated_by": GENERATED_MARKER,
            "status": "proposed" if exact else "reviewed",
            "note": (
                "Identical-name matches are proposed and not yet reviewed. "
                "Other spellings were accepted on review (see census_spelling_review.csv)."
                if exact and reviewed else
                "Matched by identical name only. Not reviewed." if exact else
                "Spellings accepted on review (see census_spelling_review.csv)."
            ),
            "ded": ded,
            "years": {
                str(y): {
                    "spellings": years[y]["spellings"],
                    "people": len(years[y]["rows"]),
                }
                for y in sorted(years)
            },
            "corrections": applied,
        })
        attached += 1
        print(f"attached: {name} ({logainm_id}) -> "
              + ", ".join(f"{y}: {len(years[y]['rows'])}" for y in sorted(years)))

    print()
    print(f"{ded} DED townlands: {len(places)}")
    print(f"Cases with census attached: {attached}")
    print(f"Townlands checked with no return: {checked_none}")
    print(f"Authored census left untouched because it differs: {skipped_authored}")
    print(f"Spellings listed for review: {len(review_rows)}")
    print()
    return review_rows, {"attached": attached, "checked_none": checked_none, "skipped": skipped_authored}


def main():
    late = [y for y in YEARS if y > MAX_PUBLISHED_CENSUS]
    if late:
        fail(f"Census years after {MAX_PUBLISHED_CENSUS} are not published: {late}")
    places_all = read_csv(PLACES_CSV)
    index = read_case_index()
    review_old = read_review()
    deds = discover_deds()
    if not deds:
        fail(f"No census files found in {CENSUS_DIR}")

    review_rows, done, skipped = [], [], []
    for ded in sorted(deds):
        result = attach_ded(ded, deds[ded], places_all, index, review_old)
        if result is None:
            skipped.append(ded)
            continue
        done.append(ded)
        review_rows += result[0]

    # Keep review rows of DEDs not handled in this run, so nothing a person decided is lost.
    kept = [r for (d, _y, _s), r in review_old.items() if d not in done]
    all_rows = review_rows + kept

    REVIEW_CSV.parent.mkdir(parents=True, exist_ok=True)
    with REVIEW_CSV.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=REVIEW_FIELDS)
        writer.writeheader()
        writer.writerows(sorted(all_rows, key=lambda r: (r["ded"], str(r["census_year"]), r["census_spelling"])))

    print(f"DEDs attached: {', '.join(done) or 'none'}")
    if skipped:
        print(f"DEDs with census files but not in the place layer yet (WP3): {', '.join(skipped)}")
    print(f"Review file: {REVIEW_CSV.relative_to(ROOT)} ({len(all_rows)} rows)")


if __name__ == "__main__":
    main()
