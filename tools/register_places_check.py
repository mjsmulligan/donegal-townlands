"""Check residences in a Drumhome register raw file against the parish's townlands in the place layer.

Read-only on the raw file. Writes a review CSV of every residence as read, with a match status and
candidates. It never edits a reading: a doubtful or unmatched residence stays as the clerk wrote it.

Statuses: in_parish (one parish townland), parish_ambiguous (the name fits more than one parish townland
once a suffix such as Upper, Barr or Glebe is set aside, for example Ardeelan; every candidate is listed),
verified_alias, external (a place the user identified outside the study area), near_parish, known_elsewhere, near_elsewhere, not_read, unmatched.
A name written in full (Mullanasole, Mullanasole Barr) is matched to that townland before suffixes are dropped.
The parish is civil parish 785 in data/processed/places/places.csv. Whole names and agreed aliases are resolved by the
shared matcher (tools/place_match.py) with the parish as the scope; the review statuses (suffixes dropped, near, known
elsewhere) are this check's own.

    python tools/register_places_check.py baptisms|marriages [--out FILE]
"""
import argparse, csv, difflib, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import place_match  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/source/nli_parish/drumhome/raw"
PLACES = place_match.PLACES
EXTERNAL = ROOT / "data/reference/external_places.csv"
PARISH_ID = place_match.REGISTER_PARISH["drumhome"]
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


class Context:
    """What a check needs: the review tables, and the shared matcher's inputs for the parish."""
    def __init__(self, parish, elsewhere, alias, held=None, alias_rows=None, parish_ids=None, external=None):
        self.parish, self.elsewhere, self.alias = parish, elsewhere, alias
        self.held, self.alias_rows, self.parish_ids = held or {}, alias_rows or {}, parish_ids
        self.external = external or {}


def load(path=PLACES, alias_path=place_match.ALIASES, parish_id=PARISH_ID):
    parish, elsewhere, alias = Names(), Names(), Names()
    parish_ids = place_match.townland_ids(path, civil_parish_id=parish_id)
    for r in place_match.read_csv(path):
        if r["place_type"] != "townland":
            continue
        elsewhere.add(r["name_en"], r["name_en"])
        if r["logainm_id"] in parish_ids:
            for part in re.split(r" or |, ", r["name_en"]):
                parish.add(part, r["name_en"])
    # Only an alias whose townland is in the parish is a verified alias here; the others are another parish's.
    alias_rows = place_match.aliases(alias_path)
    for r in alias_rows.values():
        if r["logainm_id"] in parish_ids:
            alias.add(r["alias"], r["townland"])
    external = {}
    if EXTERNAL.is_file():           # places the user has identified outside the study area (data/reference/external_places.csv)
        for r in place_match.read_csv(EXTERNAL):
            if r["status"] == "verified":
                external[key(r["written"])] = r["identification"] + ", " + r["region"]
    return Context(parish, elsewhere, alias, place_match.townlands(path), alias_rows, parish_ids, external)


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


def classify(raw, ctx):
    parish, elsewhere, alias = ctx.parish, ctx.elsewhere, ctx.alias
    k = key(raw)
    if not k or "illegible" in raw or "blank" in raw or "not read" in raw:
        return "not_read", "", ""
    # The shared matcher: a whole townland name in the parish, then an agreed alias.
    _, name, how = place_match.resolve(raw.replace("[?]", ""), ctx.held, {}, scope=ctx.parish_ids)
    if how == "exact":
        return "in_parish", name, "1.00"
    _, name, how = place_match.resolve(raw.replace("[?]", ""), {}, ctx.alias_rows, scope=ctx.parish_ids)
    if how == "alias":
        return "verified_alias", name, "1.00"
    # This check's own review tiers: a part of a double name (Laghy Barr), then suffixes dropped, then near names.
    exact = full(raw)
    if exact in parish.exact:
        return "in_parish", parish.exact[exact], "1.00"
    if k in parish:
        # Matches only once a suffix is dropped: one townland is a match, several are for review.
        n = parish.count(k) if isinstance(parish, Names) else 1
        return ("in_parish" if n == 1 else "parish_ambiguous"), parish[k], "1.00"
    if k in alias:
        return "verified_alias", alias[k], "1.00"
    if k in ctx.external:
        return "external", ctx.external[k], "1.00"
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
    ctx = load()
    rows = list(csv.DictReader(open(RAW / f"drumhome_{a.kind}_raw.csv", encoding="utf-8-sig", newline="")))
    out = csv.writer(open(a.out, "w", encoding="utf-8", newline="")) if a.out else csv.writer(sys.stdout)
    out.writerow(["row_id", "field", "as_read", "doubtful", "status", "candidates", "similarity"])
    for r in rows:
        for f, v in fields(a.kind, r["reading_1"]):
            st, cand, sim = classify(v, ctx)
            out.writerow([r["row_id"], f, v, "yes" if "[?]" in v else "", st, cand, sim])


if __name__ == "__main__":
    main()
