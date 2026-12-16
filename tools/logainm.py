#!/usr/bin/env python3
"""Fetch a dated Logainm snapshot and build the derived place table (WP3).

Provenance: the response parsing and the child-townland query are adapted from
GRA `src/ingest/fetch_places.py` (mjsmulligan/irish-genealogy-research, commit
1dab647, PolyForm Noncommercial; the user is the copyright holder). The database
code, the person-matching context and the CSV schema were not carried over.

Commands:
    python tools/logainm.py fetch --id 111482 [--id ...] [--date YYYY-MM-DD]
    python tools/logainm.py fetch --town 1414072 [--town ...] [--date YYYY-MM-DD]
    python tools/logainm.py check [--date YYYY-MM-DD]
    python tools/logainm.py shape --place 1414072 [--date YYYY-MM-DD]
    python tools/logainm.py build [--date YYYY-MM-DD]

`--id` takes a DED and fetches its townlands. `--town` takes a town or village and fetches the place itself and its
streets (Logainm category SR), so the town and each street get a row in places.csv, a street pointing at its town in
parent_id. A snapshot may hold both.

The API key is read from the LOGAINM_API_KEY environment variable and is never
written to disk. Raw responses are saved byte for byte under
data/source/logainm/<date>/raw/ (ignored by git until the licence question in
docs/GAZETTEER_SPEC.md is settled). The snapshot manifest, which holds
a SHA-256 for every raw file, is committed. The place table is derived only from
the raw files, so it can be regenerated at any time.

Logainm data: Government of Ireland, CC BY 4.0. Logainm's explanatory notes and
collected citations are outside that licence; `check` reports any such fields.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
SNAPSHOT_ROOT = ROOT / "data" / "source" / "logainm"
PLACES_CSV = ROOT / "data" / "processed" / "places" / "places.csv"
BASE_URL = "https://www.logainm.ie/api/v1.1/"
PAGE_SIZE = 1000

PLACE_FIELDS = [
    "logainm_id", "name_en", "name_ga", "place_type",
    "ded_id", "civil_parish_id", "barony_id", "county_id",
    "latitude", "longitude", "snapshot_date", "parent_id",
]
# parent_id is the town a street belongs to. It is blank for every other place type, whose parents are in the
# ded_id, civil_parish_id, barony_id and county_id columns.
STREET_CATEGORY = "SR"
TOWNLAND_CATEGORY = "BF"
MANIFEST_FIELDS = ["file", "kind", "logainm_id", "query", "retrieved_at", "sha256", "licence_note"]
LICENCE_NOTE = (
    "Logainm placename data CC BY 4.0 (Government of Ireland). Logainm notes and "
    "collected citations are excluded from that licence."
)

API_TYPE_MAP = {
    "electoral division": "ded",
    "townland": "townland",
    "civil parish": "civil_parish",
    "barony": "barony",
    "county": "county",
    "province": "province",
    "town": "town",
    "village": "town",
}
# Keys whose presence in a raw response means text outside the CC BY licence.
SUSPECT_KEY = re.compile(r"note|citation|source|reference|etymolog", re.IGNORECASE)


# ---------------------------------------------------------------------------
# Parsing (pure functions, adapted from GRA fetch_places.py)
# ---------------------------------------------------------------------------

def _safe_get(data, key, default=None):
    if not isinstance(data, dict):
        return default
    for k, v in data.items():
        if k.lower() == key.lower():
            return v
    return default


def name_en(place: dict) -> str:
    name = _safe_get(place, "nameEN") or _safe_get(place, "defaultName") or ""
    if not name:
        placenames = _safe_get(place, "placenames", []) or []
        for pn in placenames:
            if _safe_get(pn, "language", "") == "en":
                name = _safe_get(pn, "wording", "") or ""
                if name:
                    break
        if not name and placenames:
            name = _safe_get(placenames[0], "wording", "") or ""
    return name.strip()


def name_ga(place: dict) -> str:
    name = _safe_get(place, "nameGA") or ""
    if not name:
        for pn in _safe_get(place, "placenames", []) or []:
            if _safe_get(pn, "language", "") == "ga":
                name = _safe_get(pn, "wording", "") or ""
                if name:
                    break
    return name.strip()


def place_type(place: dict) -> str:
    categories = _safe_get(place, "categories", [])
    if categories and isinstance(categories, list):
        raw = (_safe_get(categories[0], "nameEN", "") or "").lower().strip()
        return API_TYPE_MAP.get(raw, raw)
    return ""


def coordinates(place: dict):
    geo = _safe_get(place, "geography", {})
    coords = _safe_get(geo, "coordinates", [])
    if isinstance(coords, list) and coords:
        coords = coords[0]
    lat = _safe_get(coords, "latitude")
    lon = _safe_get(coords, "longitude")
    try:
        return (float(lat) if lat else None), (float(lon) if lon else None)
    except (TypeError, ValueError):
        return None, None


def parents(place: dict) -> dict:
    """Parent Logainm IDs from `includedIn`, keyed by level."""
    out = {"county_id": None, "barony_id": None, "civil_parish_id": None, "ded_id": None}
    for item in _safe_get(place, "includedIn", []) or []:
        category = _safe_get(item, "category", {})
        cat_id = str(_safe_get(category, "id", "")).upper()
        cat_name = (_safe_get(category, "nameEN", "") or "").lower()
        try:
            item_id = int(_safe_get(item, "id"))
        except (TypeError, ValueError):
            continue
        if cat_id == "CON" or cat_name == "county":
            out["county_id"] = item_id
        elif cat_id == "BAR" or cat_name == "barony":
            out["barony_id"] = item_id
        elif cat_id == "PAR" or cat_name == "civil parish":
            out["civil_parish_id"] = item_id
        elif cat_id in ("TR", "ED") or cat_name == "electoral division":
            out["ded_id"] = item_id
    return out


def place_row(place: dict, logainm_id: int, snapshot_date: str, root_id=None, root_type=""):
    lat, lon = coordinates(place)
    par = parents(place)
    ptype = place_type(place)
    # As in GRA: when the fetch root is a DED, it is the DED of its children.
    if root_type == "ded" and not par["ded_id"] and ptype == "townland":
        par["ded_id"] = root_id
    # Every child of a town fetched with the street category is a street, whatever name Logainm gives its category.
    parent_id = ""
    if root_type == "town" and ptype not in ("town", "ded"):
        ptype, parent_id = "street", root_id
    return {
        "logainm_id": logainm_id,
        "name_en": name_en(place),
        "name_ga": name_ga(place),
        "place_type": ptype,
        "ded_id": par["ded_id"] or "",
        "civil_parish_id": par["civil_parish_id"] or "",
        "barony_id": par["barony_id"] or "",
        "county_id": par["county_id"] or "",
        "latitude": "" if lat is None else lat,
        "longitude": "" if lon is None else lon,
        "snapshot_date": snapshot_date,
        "parent_id": parent_id,
    }


def suspect_paths(data, prefix=""):
    """Paths of keys that look like notes, citations or sources, with non-empty values."""
    found = []
    if isinstance(data, dict):
        for k, v in data.items():
            path = f"{prefix}.{k}" if prefix else str(k)
            if SUSPECT_KEY.search(str(k)) and v not in (None, "", [], {}):
                found.append(path)
            found.extend(suspect_paths(v, path))
    elif isinstance(data, list):
        for i, v in enumerate(data):
            found.extend(suspect_paths(v, f"{prefix}[{i}]"))
    return found


# ---------------------------------------------------------------------------
# Snapshot files
# ---------------------------------------------------------------------------

def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def snapshot_dir(date: str) -> pathlib.Path:
    return SNAPSHOT_ROOT / date


def read_manifest(date: str) -> list[dict]:
    path = snapshot_dir(date) / "snapshot_manifest.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def write_manifest(date: str, rows: list[dict]) -> None:
    path = snapshot_dir(date) / "snapshot_manifest.csv"
    rows = sorted(rows, key=lambda r: r["file"])
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=MANIFEST_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def verify_snapshot(date: str) -> list[str]:
    errors = []
    base = snapshot_dir(date)
    for row in read_manifest(date):
        path = base / row["file"]
        if not path.is_file():
            errors.append(f"missing raw file: {row['file']}")
        elif sha256_bytes(path.read_bytes()) != row["sha256"]:
            errors.append(f"SHA-256 mismatch: {row['file']}")
    return errors


# ---------------------------------------------------------------------------
# Fetch
# ---------------------------------------------------------------------------

def children_file(root: int, category: str, page: int) -> str:
    """Raw file name of one page of a place's children. The townland category keeps its original name, so a
    snapshot made before streets were fetched still verifies."""
    if category == TOWNLAND_CATEGORY:
        return f"children_{root}_p{page}.json"
    return f"children_{root}_{category}_p{page}.json"


def fetch(ids: list[int], date: str, rate_delay: float = 0.1, towns: list[int] | None = None) -> int:
    import requests  # imported here so tests and `build` need no network library

    api_key = os.environ.get("LOGAINM_API_KEY")
    if not api_key:
        print("Set the LOGAINM_API_KEY environment variable. The key is never saved.", file=sys.stderr)
        return 1
    base = snapshot_dir(date)
    raw = base / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    manifest = {r["file"]: r for r in read_manifest(date) if (base / r["file"]).is_file()} if (base / "snapshot_manifest.csv").exists() else {}
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    session = requests.Session()
    session.headers.update({"Accept": "application/json", "X-Api-Key": api_key})
    failures = []

    def save(name: str, kind: str, lid, query: str, content: bytes) -> None:
        (raw / name).write_bytes(content)
        manifest[f"raw/{name}"] = {
            "file": f"raw/{name}", "kind": kind, "logainm_id": lid, "query": query,
            "retrieved_at": stamp, "sha256": sha256_bytes(content), "licence_note": LICENCE_NOTE,
        }

    def get_place(lid: int):
        name = f"place_{lid}.json"
        if (raw / name).exists():  # resumable: never refetch inside one snapshot
            return json.loads((raw / name).read_text(encoding="utf-8"))
        resp = session.get(f"{BASE_URL}{lid}")
        resp.raise_for_status()
        save(name, "place", lid, f"GET {lid}", resp.content)
        time.sleep(rate_delay)
        return resp.json()

    roots = [(root, TOWNLAND_CATEGORY) for root in ids] + [(root, STREET_CATEGORY) for root in (towns or [])]
    for root, category in roots:
        root_data = get_place(root)
        page = 1
        while True:
            name = children_file(root, category, page)
            params = {"PlaceID": root, "CategoryID": category, "Page": page}
            if (raw / name).exists():
                data = json.loads((raw / name).read_text(encoding="utf-8"))
            else:
                resp = session.get(BASE_URL, params=params)
                resp.raise_for_status()
                save(name, "children", root, f"GET ?PlaceID={root}&CategoryID={category}&Page={page}", resp.content)
                data = resp.json()
                time.sleep(rate_delay)
            results = _safe_get(data, "results", []) or []
            for summary in results:
                try:
                    cid = int(_safe_get(summary, "id"))
                except (TypeError, ValueError):
                    failures.append(f"unparseable child id under {root}: {_safe_get(summary, 'id')}")
                    continue
                try:
                    get_place(cid)
                except Exception as exc:  # keep going, report at the end
                    failures.append(f"{cid}: {exc}")
            total = _safe_get(data, "count") or _safe_get(data, "total")
            if not results or len(results) < PAGE_SIZE:
                break
            if total is not None and page * PAGE_SIZE >= int(total):
                break
            page += 1
        print(f"root {root} ({name_en(root_data)}): done")
    write_manifest(date, list(manifest.values()))
    for line in failures:
        print(f"WARNING: {line}", file=sys.stderr)
    print(f"snapshot {date}: {len(manifest)} files; run `check` before committing anything")
    return 1 if failures else 0


# ---------------------------------------------------------------------------
# Check and build
# ---------------------------------------------------------------------------

def check(date: str) -> int:
    errors = verify_snapshot(date)
    base = snapshot_dir(date)
    flagged = {}
    for row in read_manifest(date):
        path = base / row["file"]
        if path.is_file():
            paths = suspect_paths(json.loads(path.read_text(encoding="utf-8")))
            if paths:
                flagged[row["file"]] = sorted(set(re.sub(r"\[\d+\]", "[]", p) for p in paths))
    for err in errors:
        print(err, file=sys.stderr)
    if flagged:
        keys = sorted({p for v in flagged.values() for p in v})
        print(f"{len(flagged)} raw files hold fields that may be notes or citations (outside CC BY 4.0):")
        for key in keys:
            print(f"  {key}")
        print("Do not commit raw files until the user has decided.")
    elif not errors:
        print("snapshot ok: checksums match, no note or citation fields found")
    return 1 if errors else 0


OUTLINE_KEY = re.compile(r"polygon|geojson|boundar|geometry|outline|ring|shape|wkt", re.IGNORECASE)


def key_paths(data, prefix=""):
    """{path: type name} for every key in a response, lists collapsed to [] (the longest list is reported as its
    length). Names and types only: no value is ever returned, so the result holds no Logainm text."""
    out = {}
    if isinstance(data, dict):
        for k, v in data.items():
            path = f"{prefix}.{k}" if prefix else str(k)
            out[path] = type(v).__name__
            out.update(key_paths(v, path))
    elif isinstance(data, list):
        out[prefix + "[]"] = f"list of {len(data)}"
        for v in data:
            for path, kind in key_paths(v, prefix + "[]").items():
                if path not in out or out[path].startswith("list"):
                    out[path] = kind
    return out


def shape(date: str, place_id: int) -> int:
    """Print the key structure of one place's raw response, and flag any key that could hold an outline.

    The raw files are never committed (check reports why), so this is how a run shows what a response holds."""
    path = snapshot_dir(date) / "raw" / f"place_{place_id}.json"
    if not path.is_file():
        print(f"No raw file for place {place_id} in snapshot {date}.", file=sys.stderr)
        return 1
    paths = key_paths(json.loads(path.read_text(encoding="utf-8")))
    print(f"keys in place {place_id} (names and types only):")
    for p in sorted(paths):
        print(f"  {p}  {paths[p]}")
    found = sorted(p for p in paths if OUTLINE_KEY.search(p.split(".")[-1]))
    print("keys that could hold an outline: " + (", ".join(found) if found else "none"))
    coords = _safe_get(_safe_get(json.loads(path.read_text(encoding="utf-8")), "geography", {}), "coordinates", [])
    print(f"geography.coordinates entries: {len(coords) if isinstance(coords, list) else 'not a list'}")
    return 0


def build_rows(date: str) -> list[dict]:
    base = snapshot_dir(date)
    manifest = read_manifest(date)
    roots = {}
    for row in manifest:
        if row["kind"] == "children":
            roots[int(row["logainm_id"])] = True
    rows = {}
    for row in manifest:
        if row["kind"] != "place":
            continue
        lid = int(row["logainm_id"])
        data = json.loads((base / row["file"]).read_text(encoding="utf-8"))
        rows[lid] = (data, row)
    out = {}
    root_types = {lid: place_type(rows[lid][0]) for lid in roots if lid in rows}
    parent_of = {}
    for row in manifest:  # child -> root, from the child list files
        if row["kind"] == "children":
            data = json.loads((base / row["file"]).read_text(encoding="utf-8"))
            for item in _safe_get(data, "results", []) or []:
                try:
                    parent_of.setdefault(int(_safe_get(item, "id")), int(row["logainm_id"]))
                except (TypeError, ValueError):
                    pass
    for lid, (data, _) in rows.items():
        root = parent_of.get(lid)
        out[lid] = place_row(data, lid, date, root, root_types.get(root, ""))
    return [out[k] for k in sorted(out)]


def write_places(rows: list[dict], path: pathlib.Path = PLACES_CSV) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=PLACE_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_places(path: pathlib.Path = PLACES_CSV) -> list[dict]:
    if not path.is_file():
        return []
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def merge_rows(existing: list[dict], new: list[dict]) -> list[dict]:
    """Keep every existing place; a place in the new snapshot replaces the row with the same id."""
    merged = {int(r["logainm_id"]): r for r in existing}
    for r in new:
        merged[int(r["logainm_id"])] = r
    return [merged[k] for k in sorted(merged)]


PARENT_FIELDS = ("ded_id", "civil_parish_id", "barony_id", "county_id")
CORRECTIONS_CSV = ROOT / "data" / "reference" / "place_corrections.csv"
CORRECTABLE_FIELDS = PARENT_FIELDS


def read_corrections(path: pathlib.Path = CORRECTIONS_CSV) -> list[dict]:
    """Verified researcher corrections to Logainm fields (data/reference/place_corrections.csv)."""
    if not path.is_file():
        return []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    for r in rows:
        if r["field"] not in CORRECTABLE_FIELDS:
            raise ValueError(f"place correction for {r['logainm_id']}: field {r['field']} cannot be corrected")
    return [r for r in rows if r["status"] == "verified"]


def apply_corrections(rows: list[dict], corrections: list[dict]) -> tuple[list[dict], list[str]]:
    """Apply verified corrections. A correction applies only while Logainm still gives the value it corrects,
    so a fix made upstream is reported rather than overwritten. Returns (rows, notes)."""
    by_id = {str(r["logainm_id"]): r for r in rows}
    notes = []
    for c in corrections:
        row = by_id.get(str(c["logainm_id"]))
        if row is None:
            continue
        have = str(row.get(c["field"], "") or "")
        if have == c["corrected_value"]:
            continue
        if have != c["logainm_value"]:
            notes.append(f"{c['name_en']} ({c['logainm_id']}): Logainm {c['field']} is now {have or 'blank'}, "
                         f"not {c['logainm_value']}; correction to {c['corrected_value']} not applied, review it")
            continue
        row[c["field"]] = c["corrected_value"]
        notes.append(f"{c['name_en']} ({c['logainm_id']}): {c['field']} {c['logainm_value']} corrected to {c['corrected_value']}")
    return rows, notes


def filter_parish(rows: list[dict], parish: int) -> list[dict]:
    """Keep the places in one civil parish, and the parent places they point to.

    A DED sits only under its county in Logainm, so its own row has no civil parish. Without this,
    a parish filter would drop the DED rows that the parish's townlands name in ded_id.
    """
    kept = [r for r in rows if str(r["civil_parish_id"]) == str(parish)]
    parents = {str(r[f]) for r in kept for f in PARENT_FIELDS if str(r.get(f, "") or "")}
    kept_ids = {str(r["logainm_id"]) for r in kept}
    kept += [r for r in rows if str(r["logainm_id"]) in parents and str(r["logainm_id"]) not in kept_ids]
    # A town sits in no civil parish in Logainm, only in a DED, so it is kept with the DED its parish's townlands
    # name, and its streets with it.
    kept_ids = {str(r["logainm_id"]) for r in kept}
    deds = {str(r["logainm_id"]) for r in kept if r.get("place_type") == "ded"}
    towns = [r for r in rows if r.get("place_type") == "town" and str(r.get("ded_id", "") or "") in deds
             and str(r["logainm_id"]) not in kept_ids]
    kept += towns
    town_ids = {str(r["logainm_id"]) for r in kept if r.get("place_type") == "town"}
    kept += [r for r in rows if r.get("place_type") == "street" and str(r.get("parent_id", "") or "") in town_ids
             and str(r["logainm_id"]) not in {str(k["logainm_id"]) for k in kept}]
    return sorted(kept, key=lambda r: int(r["logainm_id"]))


def missing_parents(rows: list[dict]) -> list[str]:
    """DED ids that a townland or town names but that have no DED row (the DED outlines need one)."""
    deds = {str(r["logainm_id"]) for r in rows if r.get("place_type") == "ded"}
    wanted = {str(r["ded_id"]) for r in rows if r.get("place_type") in ("townland", "town") and str(r.get("ded_id", "") or "")}
    return sorted(wanted - deds)


def missing_towns(rows: list[dict]) -> list[str]:
    """Town ids that a street names but that have no town row."""
    towns = {str(r["logainm_id"]) for r in rows if r.get("place_type") == "town"}
    wanted = {str(r["parent_id"]) for r in rows if r.get("place_type") == "street" and str(r.get("parent_id", "") or "")}
    return sorted(wanted - towns)


def build(date: str, replace: bool = False, parish: int | None = None) -> int:
    errors = verify_snapshot(date)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    rows = build_rows(date)
    if parish is not None:
        rows = filter_parish(rows, parish)
    if not replace:
        before = read_places()
        rows = merge_rows(before, rows)
        print(f"merged with {len(before)} existing places (use --replace to rewrite from this snapshot only)")
    rows, notes = apply_corrections(rows, read_corrections())
    for note in notes:
        print("place correction: " + note)
    missing = missing_parents(rows)
    if missing:
        print("Not written: townlands or towns name DEDs with no DED row: " + ", ".join(missing)
              + ". Fetch with those DED ids in the list.", file=sys.stderr)
        return 1
    missing = missing_towns(rows)
    if missing:
        print("Not written: streets name towns with no town row: " + ", ".join(missing)
              + ". Fetch with those town ids as --town.", file=sys.stderr)
        return 1
    write_places(rows)
    print(f"wrote {PLACES_CSV.relative_to(ROOT)}: {len(rows)} places")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("fetch", "check", "shape", "build"))
    parser.add_argument("--id", type=int, action="append", help="Logainm ID of a DED (repeatable)")
    parser.add_argument("--place", type=int, help="shape: Logainm ID of the place whose response keys are shown")
    parser.add_argument("--town", type=int, action="append", help="fetch: Logainm ID of a town or village, fetched with its streets (repeatable)")
    parser.add_argument("--date", default=dt.date.today().isoformat(), help="snapshot date, YYYY-MM-DD")
    parser.add_argument("--replace", action="store_true", help="build: rewrite places.csv from this snapshot only (old behaviour)")
    parser.add_argument("--parish", type=int, help="build: keep only places in this civil parish id, e.g. 785")
    parser.add_argument("--rate-delay", type=float, default=0.1)
    args = parser.parse_args()
    if args.command == "fetch":
        if not args.id and not args.town:
            parser.error("fetch needs at least one --id or --town")
        return fetch(args.id or [], args.date, args.rate_delay, args.town)
    if args.command == "shape":
        if not args.place:
            parser.error("shape needs --place")
        return shape(args.date, args.place)
    return check(args.date) if args.command == "check" else build(args.date, args.replace, args.parish)


if __name__ == "__main__":
    raise SystemExit(main())
