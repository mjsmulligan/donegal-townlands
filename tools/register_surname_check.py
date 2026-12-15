"""Check every surname read in the parish register raw files against local census and Griffith's evidence.

Read-only. It never edits a reading. It writes a review CSV with one row per person named in an entry
(child, father, mother, sponsors, couple, parents, witnesses) and prints a summary and a review queue.
It applies `docs/methods/image-only-source-method.md`, section 4A: census and Griffith's presence makes
a reading more plausible, absence does not disprove it, and neither decides what the clerk wrote.

Each surname is put in one tier, the strongest that applies:

  townland   the surname (or a listed variant) is held for the townland the entry gives for that
             person, in a census return (1901, 1911, 1926) or the Griffith's index
  area       held in a DED that covers the register's civil parish, but not for that townland
  elsewhere  held only in DEDs outside the register's parish
  not_found  not held anywhere: the review queue

A surname counts as matched only when the spelling is the same once case and punctuation are set aside,
or when a row of `data/reference/surname_variants.csv` links the two spellings. Similar spellings are
listed for review in `near_forms` but never make a match.

A person has a townland only where the entry ties one to them: the residence for the child and parents
of a baptism, R for the couple, PR for the parents and WR for the witnesses of a marriage. Sponsors
have none. A residence counts only where it matches a place-table townland by name or a listed alias.
The `coverage` column says when the townland's DED, or part of the parish area, has no census held, so
a weak tier there can mean missing data rather than a doubtful reading.

    python tools/register_surname_check.py [--register drumhome|tawnawilly] [--out FILE]
"""
import argparse, collections, csv, difflib, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import attach_census  # noqa: E402
import place_match as pm  # noqa: E402
import variants_reference  # noqa: E402
from register_places_check import full as place_full, key as place_key  # noqa: E402

NLI = ROOT / "data/source/nli_parish"
PLACES = ROOT / "data/processed/places/places.csv"
GRIFFITHS = ROOT / "data/source/griffiths"
OUT = ROOT / "data/processed/register_surname_check.csv"

# The register's civil parish (Logainm id) and whether a baptism names the child with a surname.
# Tawnawilly gives the child's forename only. Add a register here when its raw files are committed.
REGISTERS = {
    "drumhome": {"civil_parish": pm.REGISTER_PARISH["drumhome"], "child_surname": True},
    "tawnawilly": {"civil_parish": pm.REGISTER_PARISH["tawnawilly"], "child_surname": False},
}
TIERS = ("townland", "area", "elsewhere", "not_found")
PREFIXES = {"mc", "mac", "o", "o'"}
NOT_A_SURNAME = {"do", "ditto", "blank", "illegible", "unknown", "not", "read"}
FIELDS = ["register", "row_id", "record_type", "role", "name_as_read", "surname", "doubtful",
          "townland_as_read", "townland", "tier", "matched_as", "townland_evidence", "area_evidence",
          "elsewhere_evidence", "near_forms", "coverage"]


def skey(s):
    """The surname key used to compare spellings in the evidence checks.

    Mac, Mc, M' and a separate M ("M Kee") are one prefix, so MacKee, McKee and M'Kee share a key. Mac is folded only
    before three or more letters, so Mack and Mace stay as they are. The household and story code keeps the plain key
    in variants_reference.key."""
    text = str(s).strip()
    text = re.sub(r"^M['\u2018\u2019`\u00b4]\s*|^M\s+(?=[A-Za-z])", "Mc", text)
    k = variants_reference.key(text)
    return re.sub(r"^mac(?=[a-z]{3})", "mc", k)


def surname_of(name):
    """(surname, doubtful) from a name as read, or (None, False) when no surname is written.

    The surname is the last word, joined to a separate Mc, Mac or O before it. A name of one word is
    taken as a forename alone. Doubt marks ([?] or ?) are taken off the surname and reported."""
    name = re.sub(r"\([^)]*\)", " ", name)  # an aside such as (alias Tullybrock) is not the surname
    if "[" in name.replace("[?]", ""):
        return None, False  # a fragment such as McCo[...] cannot be checked
    words = name.replace("[?]", " [?] ").split()
    words = [w for w in words if w not in ("[?]",)]
    doubtful = "?" in name.split()[-1] if name.split() else False
    words = [w.rstrip("?").strip(",;") for w in words if w.rstrip("?").strip(",;")]
    if len(words) < 2:
        return None, False
    last = words[-1]
    if len(words) >= 3 and words[-2].lower().rstrip(".") in PREFIXES:
        last = words[-2] + ("" if words[-2].endswith("'") else " ") + last
    k = skey(last)
    if len(k) < 2 or k in NOT_A_SURNAME:
        return None, False
    return last, doubtful


def split_list(value, sep=";"):
    return [v.strip() for v in value.split(sep)]


def people(reading, record_type, child_surname):
    """Yield (role, name, residence or '') for every person named in a reading string."""
    parts = [p.strip() for p in reading.split("|")]
    tagged = {}
    for p in parts:
        m = re.match(r"^([A-Za-z]+):\s*(.*)$", p)
        if m:
            tagged.setdefault(m[1], m[2])
    if record_type.startswith("bapt"):
        residence = ""
        if "M" in tagged:
            after = parts[[i for i, p in enumerate(parts) if p.startswith("M:")][0] + 1:]
            residence = next((p for p in after if not re.match(r"^[A-Za-z]+:", p)), "")
        if child_surname and len(parts) > 1:
            yield "child", parts[1], residence
        for tag, role in (("F", "father"), ("M", "mother")):
            if tagged.get(tag):
                yield role, tagged[tag], residence
        for s in split_list(tagged.get("S", "")):
            if s:
                yield "sponsor", s, ""
    else:
        couple = split_list(parts[1], " x ") if len(parts) > 1 else []
        res = split_list(tagged.get("R", "")) if tagged.get("R") else []
        for i, (n, role) in enumerate(zip(couple, ("groom", "bride"))):
            yield role, n, res[i] if i < len(res) else ""
        parents = split_list(tagged.get("Par", "")) if tagged.get("Par") else []
        pres = split_list(tagged.get("PR", "")) if tagged.get("PR") else []
        for i, pair in enumerate(parents):
            side = ("groom", "bride")[i] if i < 2 else "other"
            for j, n in enumerate(split_list(pair, " et ")):
                yield f"{side}_{('father', 'mother')[j] if j < 2 else 'parent'}", n, pres[i] if i < len(pres) else ""
        wres = split_list(tagged.get("WR", "")) if tagged.get("WR") else []
        for i, n in enumerate(split_list(tagged.get("W", ""))):
            if n:
                yield "witness", n, wres[i] if i < len(wres) else ""


class Evidence:
    """Surnames held by townland and by DED, from the census files and the Griffith's index."""

    def __init__(self):
        self.places = list(csv.DictReader(open(PLACES, encoding="utf-8-sig", newline="")))
        self.by_id = {r["logainm_id"]: r for r in self.places}
        self.ded_name = {r["logainm_id"]: r["name_en"] for r in self.places if r["place_type"] == "ded"}
        self.townland = collections.defaultdict(lambda: collections.defaultdict(set))  # tid -> key -> labels
        self.ded = collections.defaultdict(lambda: collections.defaultdict(set))       # ded_id -> key -> labels
        self.forms = collections.defaultdict(collections.Counter)                       # ded_id -> spellings
        self.held_deds = set()
        self._census()
        self._griffiths()

    def _add(self, surname, tid, ded_id, label):
        k = skey(surname)
        if len(k) < 2:
            return
        if tid:
            self.townland[tid][k].add(label)
        if ded_id:
            self.ded[ded_id][k].add(label)
            self.forms[ded_id][surname.strip().title() if surname.isupper() else surname.strip()] += 1

    def _census(self):
        review = attach_census.read_review()
        for ded, files in attach_census.discover_deds().items():
            ded_ids = attach_census.register_ded_ids(ded, self.places)
            self.held_deds.update(ded_ids)
            names = {attach_census.normalise_name(r["name_en"]): r["logainm_id"] for r in self.places
                     if r["place_type"] == "townland" and r["ded_id"] in ded_ids}
            for year, path in files.items():
                for row in csv.DictReader(open(path, encoding="utf-8-sig", newline="")):
                    if not attach_census.row_in_ded(row, ded, ded_ids, year):
                        continue  # a row of another DED (Magheraclogher in the Clogher files)
                    spelling = row.get("townland", "")
                    tid = names.get(attach_census.normalise_name(spelling))
                    if not tid:
                        r = review.get((ded, str(year), spelling))
                        if r and r.get("status", "").startswith("accepted"):
                            tid = r.get("accepted_logainm_id") or None
                    # a row whose townland is not placed counts for every DED its file stands for
                    targets = [self.by_id[tid]["ded_id"]] if tid in self.by_id else ded_ids
                    for i, ded_id in enumerate(targets or [""]):
                        self._add(row.get("surname", ""), tid if i == 0 else None, ded_id, f"{year} census")

    def _griffiths(self):
        master = GRIFFITHS / "donegal_griffiths_parish_master_complete.csv"
        place_ids = {}
        if master.is_file():
            for r in csv.DictReader(open(master, encoding="utf-8-sig", newline="")):
                place_ids[r["askaboutireland_place_id"]] = r["logainm_id"]
        for path in sorted(GRIFFITHS.glob("*_griffiths_individuals.csv")):
            for r in csv.DictReader(open(path, encoding="utf-8-sig", newline="")):
                tid = place_ids.get(r.get("askaboutireland_place_id", ""))
                ded_id = self.by_id[tid]["ded_id"] if tid in self.by_id else ""
                self._add(r.get("occupier_surname_as_indexed", ""), tid, ded_id, "Griffith's")


def variant_keys(rows):
    """key -> set of keys linked to it by rows of the surname dictionary (itself included)."""
    out = collections.defaultdict(set)
    for r in rows:
        ks = {skey(s) for s in r["spellings"]}
        for k in ks:
            out[k] |= ks
    return out


def find(k, variants, table):
    """(matched key, labels) for the first spelling of k held in table, or (None, set())."""
    for cand in [k] + sorted(variants.get(k, set()) - {k}):
        if cand in table and table[cand]:
            return cand, table[cand]
    return None, set()


def place_index(civil_parish):
    """The shared matcher's inputs for a register's parish, and this check's looser tables (suffixes dropped) for the
    residences the matcher does not settle."""
    places = list(csv.DictReader(open(PLACES, encoding="utf-8-sig", newline="")))
    inside, outside = collections.defaultdict(list), collections.defaultdict(list)
    for r in places:
        if r["place_type"] == "townland":
            for k in {place_full(r["name_en"]), place_key(r["name_en"])}:
                (inside if r["civil_parish_id"] == civil_parish else outside)[k].append(r["logainm_id"])
    shared = (pm.townlands(), pm.aliases(), pm.townland_ids(civil_parish_id=civil_parish))
    return shared, inside, outside


def resolve_place(text, index):
    """Logainm IDs for a residence. The shared matcher goes first, with the register's parish settling a name shared
    by two townlands; a residence it cannot place is tried against the looser tables."""
    if not text or not place_key(text):
        return []
    (held, alias_rows, parish_ids), inside, outside = index
    lid, _, how = pm.resolve(text, held, alias_rows, prefer=parish_ids)
    if lid:
        return [lid]
    for table in (inside, outside):
        for k in (place_full(text), place_key(text)):
            if table.get(k):
                return sorted(set(table[k]))
    return []


def labels(ev):
    return "; ".join(sorted(ev))


def check(register, ev, variants, verbose_forms=True):
    cfg = REGISTERS[register]
    area = {r["ded_id"] for r in ev.places if r["place_type"] == "townland" and r["civil_parish_id"] == cfg["civil_parish"]}
    area_held = area & ev.held_deds
    missing = sorted(ev.ded_name.get(d, d) for d in area - ev.held_deds)
    area_forms = collections.Counter()
    for d in area_held:
        area_forms.update(ev.forms[d])
    index = place_index(cfg["civil_parish"])
    for path in sorted((NLI / register / "raw").glob("*_raw.csv")):
        for r in csv.DictReader(open(path, encoding="utf-8-sig", newline="")):
            reading = r.get("resolved_reading") or r.get("reading_1") or ""
            for role, name, residence in people(reading, r["record_type"], cfg["child_surname"]):
                surname, doubtful = surname_of(name)
                if not surname:
                    continue
                k = skey(surname)
                tids = resolve_place(residence, index)
                t_key, t_ev = None, set()
                for tid in tids:
                    t_key, t_ev = find(k, variants, ev.townland.get(tid, {}))
                    if t_key:
                        break
                a_ev, a_key = collections.defaultdict(set), None
                for d in sorted(area_held):
                    m, e = find(k, variants, ev.ded.get(d, {}))
                    if m:
                        a_key = a_key or m
                        a_ev[ev.ded_name.get(d, d)] |= e
                o_ev, o_key = collections.defaultdict(set), None
                for d in sorted(ev.held_deds - area_held):
                    m, e = find(k, variants, ev.ded.get(d, {}))
                    if m:
                        o_key = o_key or m
                        o_ev[ev.ded_name.get(d, d)] |= e
                tier = ("townland" if t_key else "area" if a_key else "elsewhere" if o_key else "not_found")
                matched = t_key or a_key or o_key or ""
                cover = []
                tid_deds = {ev.by_id[t]["ded_id"] for t in tids if t in ev.by_id}
                if residence and place_key(residence) and not tids:
                    cover.append("residence not matched to a townland")
                if tids and not tid_deds & ev.held_deds:
                    cover.append("townland DED not held: " + ", ".join(sorted(ev.ded_name.get(d, d) for d in tid_deds)))
                if tier in ("elsewhere", "not_found") and missing:
                    cover.append("parish DEDs not held: " + ", ".join(missing))
                near = ""
                if tier != "townland":
                    pool = {skey(f): f for f in area_forms}
                    hits = difflib.get_close_matches(k, [p for p in pool if p != k], n=3, cutoff=0.75)
                    near = "; ".join(pool[h] for h in hits)
                yield {
                    "register": register, "row_id": r["row_id"], "record_type": r["record_type"], "role": role,
                    "name_as_read": name, "surname": surname, "doubtful": "yes" if doubtful else "",
                    "townland_as_read": residence,
                    "townland": "; ".join(ev.by_id[t]["name_en"] for t in tids if t in ev.by_id),
                    "tier": tier, "matched_as": "" if matched == k else matched,
                    "townland_evidence": labels(t_ev),
                    "area_evidence": "; ".join(f"{d} {', '.join(sorted(e))}" for d, e in sorted(a_ev.items())),
                    "elsewhere_evidence": "; ".join(f"{d} {', '.join(sorted(e))}" for d, e in sorted(o_ev.items())),
                    "near_forms": near, "coverage": "; ".join(cover),
                }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--register", choices=sorted(REGISTERS))
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    ev = Evidence()
    variants = variant_keys(variants_reference.load())
    rows = []
    for reg in [a.register] if a.register else sorted(REGISTERS):
        if (NLI / reg / "raw").is_dir():
            rows.extend(check(reg, ev, variants))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    for reg in sorted({r["register"] for r in rows}):
        mine = [r for r in rows if r["register"] == reg]
        counts = collections.Counter(r["tier"] for r in mine)
        print(f"{reg}: {len(mine)} names; " + ", ".join(f"{t} {counts.get(t, 0)}" for t in TIERS))
        queue = collections.defaultdict(list)
        for r in mine:
            if r["tier"] == "not_found":
                queue[r["surname"]].append(r["row_id"])
        for s in sorted(queue, key=str.casefold):
            ids = sorted(set(queue[s]))
            print(f"  not found: {s}  ({len(ids)} entr{'y' if len(ids) == 1 else 'ies'}: {', '.join(ids[:6])}{' ...' if len(ids) > 6 else ''})")
    print(f"written: {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")


if __name__ == "__main__":
    main()
