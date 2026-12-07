"""Check residences in a Drumhome register raw file against the parish townland list.

Read-only on the raw file. Writes a review CSV of every residence as read, with a match status and
candidates. It never edits a reading: a doubtful or unmatched residence stays as the clerk wrote it.

Statuses: in_parish (one parish townland), parish_ambiguous (the name fits more than one parish townland
once a suffix such as Upper, Barr or Glebe is set aside, for example Ardeelan; every candidate is listed),
verified_alias, near_parish, known_elsewhere, near_elsewhere, not_read, unmatched.
A name written in full (Mullanasole, Mullanasole Barr) is matched to that townland before suffixes are dropped.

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


def key(s, strip_suffix=True):
    s = s.lower().replace("'s", "").replace("[?]", "")
    if strip_suffix:
        s = SUFFIX.sub("", s)
    return re.sub(r"[^a-z]", "", s)


def full(s):
    """The key with suffixes kept, so Mullanasole and Mullanasole Barr stay apart."""
    return key(s, strip_suffix=False)


class Names(dict):
    """A key to place name map that keeps every name sharing a key, in the order first seen.

    Looking up a key gives the names joined with "; ", so two townlands that differ only by a suffix
    (Rath and Rath Mountain) are both offered rather than whichever came first. `exact` holds the
    suffix-kept keys, which are tried first.
    """
    def __init__(self):
        super().__init__()
        self.all, self.exact = {}, {}

    def add(self, text, name):
        names = self.all.setdefault(key(text), [])
        if name not in names:
            names.append(name)
        self[key(text)] = "; ".join(names)
        self.exact.setdefault(full(text), name)

    def count(self, k):
        return len(self.all.get(k, []))


def load():
    parish, elsewhere, alias = Names(), Names(), Names()
    for r in csv.DictReader(open(PARISH, encoding="utf-8-sig", newline="")):
        for part in re.split(r" or |, ", r["name_en"]):
            parish.add(part, r["name_en"])
    for r in csv.DictReader(open(PLACES, encoding="utf-8-sig", newline="")):
        elsewhere.add(r["name_en"], r["name_en"])
    for path in ALIASES:
        for r in csv.DictReader(open(path, encoding="utf-8-sig", newline="")):
            if r["status"] == "verified":
                alias.add(r["alias"], r["townland"])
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
    exact = full(raw)
    if exact in getattr(parish, "exact", {}):
        return "in_parish", parish.exact[exact], "1.00"
    if exact in getattr(alias, "exact", {}):
        return "verified_alias", alias.exact[exact], "1.00"
    if k in parish:
        # Matches only once a suffix is dropped: one townland is a match, several are for review.
        n = parish.count(k) if isinstance(parish, Names) else 1
        return ("in_parish" if n == 1 else "parish_ambiguous"), parish[k], "1.00"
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
    rows = list(csv.DictReader(open(RAW / f"drumhome_{a.kind}_raw.csv", encoding="utf-8-sig", newline="")))
    out = csv.writer(open(a.out, "w", encoding="utf-8", newline="")) if a.out else csv.writer(sys.stdout)
    out.writerow(["row_id", "field", "as_read", "doubtful", "status", "candidates", "similarity"])
    for r in rows:
        for f, v in fields(a.kind, r["reading_1"]):
            st, cand, sim = classify(v, parish, elsewhere, alias)
            out.writerow([r["row_id"], f, v, "yes" if "[?]" in v else "", st, cand, sim])


if __name__ == "__main__":
    main()
