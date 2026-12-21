"""Place context pack: the places a reader should have in view before reading a record.

Reads the project place register, the verified aliases, the outside places list and the surname evidence index. It
writes nothing to the source or reference files and creates no new place list.

    python tools/place_context.py Drumhome                       townlands of a civil parish, with aliases and surnames held
    python tools/place_context.py Drumhome Donegal Killymard     several parishes in one pack
    python tools/place_context.py --district laghey              the parishes of a registrar's district
    python tools/place_context.py --near Cullionboy              the townlands nearest one, across parish boundaries
    python tools/place_context.py Drumhome --out pack.md         write the pack to a file for a companion reader

A parish is given by name or Logainm id (see data/reference/civil_parishes.csv). A registrar's district is looked up in
data/reference/registrar_districts.csv, a provisional mapping to civil parishes agreed with the user. Residences often
lie outside the district, so use `--near` for one near its edge. The pack lists, for each townland, its
Logainm id, the spellings verified as aliases, and the surnames most held there (records, as in surname_evidence.py
lookup). It also lists towns and streets in the register, and the outside places already identified.

Give `--exclude REF` (repeatable) for the batch or page being read, so its own readings are not used as context.

The pack is context, not an answer. A written place may be a townland, a town, a street, a mountain or somewhere
outside the area, and may stay unidentified. Absence from this list does not rule a reading out.
"""
import argparse, collections, math, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import place_match as pm  # noqa: E402
import surname_evidence as se  # noqa: E402

PARISHES = ROOT / "data/reference/civil_parishes.csv"
EXTERNAL = ROOT / "data/reference/external_places.csv"
DISTRICTS = ROOT / "data/reference/registrar_districts.csv"


def parish_ids(names, parishes):
    """Civil parish ids for names or ids; exits on one that is not a known parish."""
    out = []
    for n in names:
        hit = [p["civil_parish_id"] for p in parishes if n == p["civil_parish_id"] or pm.key(n) == pm.key(p["name_en"])]
        if not hit:
            sys.exit(f"{n!r} is not a known civil parish: " + ", ".join(f"{p['name_en']} ({p['civil_parish_id']})" for p in parishes))
        out.append(hit[0])
    return out


def district_parishes(names, rows=None):
    """Civil parish ids for registrar's districts; exits on a district not in the mapping."""
    rows = rows if rows is not None else pm.read_csv(DISTRICTS)
    out = []
    for n in names:
        hit = [r["civil_parish_id"] for r in rows if pm.key(r["district"]) == pm.key(n)]
        if not hit:
            sys.exit(f"{n!r} is not in the registrar's district mapping: " + ", ".join(sorted({r["district"] for r in rows})))
        out += [h for h in hit if h not in out]
    return out


def km(a, b):
    """Great-circle distance in kilometres between two register rows."""
    f = lambda r: (math.radians(float(r["latitude"])), math.radians(float(r["longitude"])))
    (p1, l1), (p2, l2) = f(a), f(b)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin((l2 - l1) / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


def surnames_held(index, townland_id, exclude=(), limit=8):
    """Most held surnames for a townland as 'Name n', counted in records, spellings of one family together."""
    pairs = collections.defaultdict(set)
    names = collections.defaultdict(collections.Counter)
    for r in index.usable(exclude):
        if r.townland == townland_id:
            pairs[r.key].add((r.source, r.ref))
            names[r.key][r.surname.title() if r.surname.isupper() else r.surname] += 1
    top = sorted(pairs, key=lambda k: (-len(pairs[k]), k))[:limit]
    return [f"{names[k].most_common(1)[0][0]} {len(pairs[k])}" for k in top]


def build(parishes=(), near=None, exclude=(), districts=(), index=None, places=None, alias_rows=None, civil=None, outside=None):
    """The pack as lines of text."""
    index = index or se.Index()
    places = places if places is not None else index.places
    civil = civil if civil is not None else pm.read_csv(PARISHES)
    alias_rows = alias_rows if alias_rows is not None else pm.read_csv(pm.ALIASES)
    outside = outside if outside is not None else pm.read_csv(EXTERNAL)
    towns = [r for r in places if r["place_type"] == "townland"]
    aliases = collections.defaultdict(list)
    for a in alias_rows:
        aliases[a["logainm_id"]].append(a["alias"])
    lines = []
    chosen, heading = [], ""
    if near:
        hit = index.find_townland(near)
        if len(hit) != 1:
            sys.exit(f"{near!r} matches {len(hit)} townlands")
        centre = index.townlands[hit[0]]
        chosen = sorted((t for t in towns if t["logainm_id"] != centre["logainm_id"]), key=lambda t: km(centre, t))[:12]
        chosen = [centre] + chosen
        heading = f"Nearest townlands to {centre['name_en']} (Logainm {centre['logainm_id']}), any parish"
    else:
        ids = parish_ids(parishes, civil) + [i for i in district_parishes(districts) if i not in parishes]
        chosen = sorted((t for t in towns if t["civil_parish_id"] in ids), key=lambda t: t["name_en"])
        heading = "Townlands of " + ", ".join(p["name_en"] for p in civil if p["civil_parish_id"] in ids)
    names = {p["civil_parish_id"]: p["name_en"] for p in civil}
    lines.append(heading + f" ({len(chosen)})")
    lines.append("Each line: name (Logainm id; parish; alias spellings verified as the same place): surnames held, records.")
    for t in chosen:
        extra = f"{names.get(t['civil_parish_id'], t['civil_parish_id'])}"
        al = aliases.get(t["logainm_id"])
        if al:
            extra += "; also written " + ", ".join(sorted(al))
        dist = f", {km(centre, t):.1f} km" if near and t is not centre else ""
        held = surnames_held(index, t["logainm_id"], exclude)
        lines.append(f"  {t['name_en']} ({t['logainm_id']}; {extra}{dist}): " + (", ".join(held) if held else "no surnames held"))
    other = [r for r in places if r["place_type"] in ("town", "street")]
    if other and not near:
        town = [r["name_en"] for r in other if r["place_type"] == "town"]
        streets = sorted(r["name_en"] for r in other if r["place_type"] == "street")
        lines.append("")
        lines.append("Not townlands, also possible residences: " + ", ".join(town) + "; streets: " + ", ".join(streets))
    if outside and not near:
        lines.append("")
        lines.append("Outside places already identified: " + ", ".join(f"{r['written']} ({r['identification']}, {r['kind']})" for r in outside))
    lines.append("")
    lines.append("Context only. A residence may be a townland, a town, a street, a mountain or a place outside this area, and may "
                 "stay unidentified. Record the reading as written first. Readings made with this pack are Context-assisted.")
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("parishes", nargs="*", help="civil parish names or Logainm ids")
    ap.add_argument("--district", action="append", default=[], metavar="NAME", help="registrar's district (repeatable)")
    ap.add_argument("--near", metavar="TOWNLAND", help="the twelve townlands nearest this one, across parishes")
    ap.add_argument("--exclude", action="append", default=[], metavar="REF")
    ap.add_argument("--out", metavar="FILE")
    args = ap.parse_args(argv)
    if bool(args.parishes or args.district) == bool(args.near):
        ap.error("give civil parishes or --district, or --near TOWNLAND")
    text = "\n".join(build(args.parishes, args.near, args.exclude, args.district)) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"written to {args.out}")
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
