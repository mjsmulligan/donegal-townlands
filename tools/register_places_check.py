"""Check residences in a Drumhome register raw file against the parish townland list.

Read-only on the raw file. Writes a review CSV of every residence as read, with a match status and
candidates. It never edits a reading: a doubtful or unmatched residence stays as the clerk wrote it.

    python tools/register_places_check.py baptisms|marriages [--out FILE]
"""
import argparse, csv, difflib, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/source/nli_parish/drumhome/raw"
PARISH = ROOT / "data/reference/drumhome_parish_townlands.csv"
PLACES = ROOT / "data/processed/places/places.csv"
ALIASES = [ROOT / "data/reference/register_place_aliases.csv", ROOT / "data/reference/civil_place_aliases.csv"]
SUFFIX = re.compile(r"\b(mountain|mountains|uplands|toplands|tops|upper|lower|east|west|barr|glebe|irish|scotch)\b")


def key(s):
    s = s.lower().replace("'s", "").replace("[?]", "")
    s = SUFFIX.sub("", s)
    return re.sub(r"[^a-z]", "", s)


def load():
    parish, elsewhere, alias = {}, {}, {}
    for r in csv.DictReader(open(PARISH)):
        for part in re.split(r" or |, ", r["name_en"]):
            parish.setdefault(key(part), r["name_en"])
    for r in csv.DictReader(open(PLACES)):
        elsewhere.setdefault(key(r["name_en"]), r["name_en"])
    for path in ALIASES:
        for r in csv.DictReader(open(path)):
            if r["status"] == "verified":
                alias.setdefault(key(r["alias"]), r["townland"])
    return parish, elsewhere, alias


def fields(kind, reading):
    """Yield (field, residence) from a reading string."""
    parts = [p.strip() for p in reading.split("|")]
    for p in parts:
        tag = p.split(":", 1)[0] if ":" in p else ""
        if kind == "marriages" and tag in ("R", "PR", "WR"):
            for i, v in enumerate(p.split(":", 1)[1].split(";")):
                yield tag, v.strip()
    if kind == "baptisms" and len(parts) >= 6:
        yield "residence", parts[5]


def classify(raw, parish, elsewhere, alias):
    k = key(raw)
    if not k or "illegible" in raw or "blank" in raw or "not read" in raw:
        return "not_read", "", ""
    if k in parish:
        return "in_parish", parish[k], "1.00"
    if k in alias:
        return "verified_alias", alias[k], "1.00"
    near = difflib.get_close_matches(k, parish.keys(), n=3, cutoff=0.72)
    if near:
        return "near_parish", "; ".join(parish[n] for n in near), f"{difflib.SequenceMatcher(None, k, near[0]).ratio():.2f}"
    if k in elsewhere:
        return "known_elsewhere", elsewhere[k], "1.00"
    near = difflib.get_close_matches(k, elsewhere.keys(), n=2, cutoff=0.8)
    if near:
        return "near_elsewhere", "; ".join(elsewhere[n] for n in near), ""
    return "unmatched", "", ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["baptisms", "marriages"])
    ap.add_argument("--out")
    a = ap.parse_args()
    parish, elsewhere, alias = load()
    rows = list(csv.DictReader(open(RAW / f"drumhome_{a.kind}_raw.csv")))
    out = csv.writer(open(a.out, "w", newline="")) if a.out else csv.writer(sys.stdout)
    out.writerow(["row_id", "field", "as_read", "doubtful", "status", "candidates", "similarity"])
    for r in rows:
        for f, v in fields(a.kind, r["reading_1"]):
            st, cand, sim = classify(v, parish, elsewhere, alias)
            out.writerow([r["row_id"], f, v, "yes" if "[?]" in v else "", st, cand, sim])


if __name__ == "__main__":
    main()
