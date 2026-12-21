"""Local surname evidence from every source held, for resolving ambiguous records.

Implements `docs/methods/cross-source-surname-evidence.md`. It reads source files and never edits them.

    python tools/surname_evidence.py lookup "Druminnin"                 surnames held for a townland
    python tools/surname_evidence.py lookup "Druminnin" McKee McBee     compare candidate readings
    python tools/surname_evidence.py check                              list cross-source spelling differences
    python tools/surname_evidence.py trial                              test against adjudicated Tawnawilly readings

For `lookup`, give `--exclude REF` (repeatable) for the record under review, or the page or batch being read: any
record whose reference starts with REF is left out.

Counts are of records, not people: census households, Griffith's index entries, register entries and civil entries.
Register readings marked doubtful or still disputed are left out, as are civil rows not read from an image.
Context-assisted readings cannot be left out yet, because no source file flags them.

`check` writes `data/processed/surname_evidence_review.csv`. Fill in `status` and `note` there; they are kept when
the file is rebuilt.
"""
import argparse, collections, csv, difflib, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import attach_census  # noqa: E402
import place_match as pm  # noqa: E402
import register_surname_check as rsc  # noqa: E402
import variants_reference  # noqa: E402

CIVIL = ROOT / "data/processed/civil_records/observations.csv"
OUT = ROOT / "data/processed/surname_evidence_review.csv"
# In the order the specification weighs them. Civil records are weighed case by case.
SOURCES = ("census 1901", "census 1911", "census 1926", "Griffith's", "Drumhome register",
           "Tawnawilly register", "civil records")
NEAR = 0.8  # how alike two spellings must be to be listed as a near form
STRONG = 0.85  # a place lead this close is listed before leads that only have the surname's support
REVIEW_FIELDS = ["logainm_id", "townland", "source", "surname", "records", "refs", "near_form", "supported_by",
                 "similarity", "status", "note"]

Record = collections.namedtuple("Record", "source key surname townland parish ref year")


def rows_of(path):
    with open(path, encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


class Index:
    def __init__(self):
        self.variants = rsc.variant_keys(variants_reference.load())
        self.places = rows_of(rsc.PLACES)
        self.townlands = {r["logainm_id"]: r for r in self.places if r["place_type"] == "townland"}
        self.records = []
        self._census()
        self._griffiths()
        self._registers()
        self._civil()

    def add(self, source, surname, townland, ref, year="", parish=""):
        key = rsc.skey(surname or "")
        if len(key) < 2 or key in rsc.NOT_A_SURNAME or "?" in surname:
            return
        if townland in self.townlands:
            parish = self.townlands[townland]["civil_parish_id"]
        else:
            townland = ""
        surname = surname.strip()
        self.records.append(Record(source, key, surname.title() if surname.isupper() else surname,
                                   townland, parish, ref, str(year)))

    def _census(self):
        review = attach_census.read_review()
        index = attach_census.read_case_index()
        aliases = {attach_census.normalise_name(r["alias"]): r for r in pm.aliases().values()}
        for ded, files in attach_census.discover_deds().items():
            ded_ids = set(attach_census.register_ded_ids(ded, self.places))
            inside = [r for r in self.townlands.values() if r["ded_id"] in ded_ids]
            held = pm.townlands(keyer=attach_census.normalise_name, rows=inside)
            scope = {r["logainm_id"] for r in inside}
            in_case = attach_census.accepted_in_case(inside, index)
            # the civil parish of rows the place layer cannot place (town streets, spellings awaiting review),
            # when the DED lies in one parish
            only = {r["civil_parish_id"] for r in inside}
            only = only.pop() if len(only) == 1 else ""
            for year, path in files.items():
                for row in rows_of(path):
                    if not attach_census.row_in_ded(row, ded, ded_ids, year):
                        continue  # a row of another DED (Magheraclogher in the Clogher files)
                    spelling = row.get("townland", "")
                    decided = review.get((ded, str(year), spelling), {})
                    if decided.get("status", "").startswith("accepted"):
                        tid = decided.get("accepted_logainm_id", "")
                    else:
                        tid = in_case.get((str(year), attach_census.normalise_name(spelling))) or pm.resolve(
                            spelling, held, aliases, scope=scope, keyer=attach_census.normalise_name)[0]
                    # one reference per household, so a large family counts once
                    house = row.get("aform_name") or f"{ded}_{spelling}_house_{row.get('house_number', '')}"
                    self.add(f"census {year}", row.get("surname", ""), tid, house, year, parish=only)

    def _griffiths(self):
        master = rsc.GRIFFITHS / "donegal_griffiths_parish_master_complete.csv"
        ids = {r["griffiths_place_id"]: r["logainm_id"] for r in rows_of(master)}
        # The printed-page transcriptions repeat these holdings, so only the index is counted.
        for path in sorted(rsc.GRIFFITHS.glob("*_griffiths_individuals.csv")):
            for row in rows_of(path):
                self.add("Griffith's", row.get("occupier_surname_as_indexed", ""),
                         ids.get(row.get("griffiths_place_id", ""), ""),
                         "GRV-" + row.get("griffiths_record_id", ""))

    def _registers(self):
        for register, cfg in rsc.REGISTERS.items():
            places = rsc.place_index(cfg["civil_parish"])
            for path in sorted((rsc.NLI / register / "raw").glob("*_raw.csv")):
                for row in rows_of(path):
                    if row.get("status") == "disputed":
                        continue
                    reading = row.get("resolved_reading") or row.get("reading_1") or ""
                    year = re.search(r"\b1[89]\d\d\b", reading.split("|")[0])
                    for _, name, residence in rsc.people(reading, row["record_type"], cfg["child_surname"]):
                        surname, doubtful = rsc.surname_of(name)
                        if not surname or doubtful:
                            continue
                        tids = rsc.resolve_place(residence, places)
                        self.add(f"{register.title()} register", surname, tids[0] if len(tids) == 1 else "",
                                 row["row_id"], year[0] if year else "", parish=cfg["civil_parish"])

    def _civil(self):
        for row in rows_of(CIVIL):
            if row["provenance"] in ("image_read", "image_checked"):
                self.add("civil records", row["surname_as_recorded"], row["logainm_id"], row["row_id"],
                         row["event_year"])

    def same(self, a, b):
        return a == b or b in self.variants.get(a, ())

    def near(self, a, b):
        if self.same(a, b):
            return 0.0
        score = difflib.SequenceMatcher(None, a, b).ratio()
        return score if score >= NEAR else 0.0

    def usable(self, exclude=()):
        return [r for r in self.records if not r.ref.startswith(tuple(exclude) or ("\0",))]

    def find_townland(self, text):
        if text in self.townlands:
            return [text]
        wanted = pm.key(text)
        hits = [i for i, r in self.townlands.items() if pm.key(r["name_en"]) == wanted]
        alias = pm.aliases().get(wanted)
        return hits or ([alias["logainm_id"]] if alias else [])


def summarise(index, records, surname, townland):
    """Evidence for one surname (variants included) in a townland and in the rest of its civil parish."""
    key, parish = rsc.skey(surname), index.townlands[townland]["civil_parish_id"]
    mine = [r for r in records if index.same(key, r.key)]
    here = {(r.source, r.ref) for r in mine if r.townland == townland}
    nearby = {(r.source, r.ref) for r in mine if r.parish == parish}
    count = lambda pairs: {s: sum(1 for p in pairs if p[0] == s) for s in SOURCES if any(p[0] == s for p in pairs)}
    years = sorted(int(r.year) for r in mine if r.year.isdigit() and r.parish == parish)
    return {
        "townland": count(here), "parish": count(nearby),
        "forms": sorted({r.surname for r in mine if r.parish == parish}),
        "years": f"{years[0]} to {years[-1]}" if years else "",
        "refs": sorted(r for _, r in here)[:5],
    }


def evidence_line(index, surname, townland_ids=(), exclude=()):
    """One line of local evidence for a surname, for a review that does not block (the civil intake dry run).

    With the townlands a row places the person in, it gives the townland and parish counts. Without one, it gives
    how many records hold the surname and in which townlands. Counts are records, as in `lookup`."""
    records = index.usable(exclude)
    key = rsc.skey(surname)
    mine = [r for r in records if index.same(key, r.key)]
    parts = []
    for tid in sorted(set(townland_ids)):
        if tid in index.townlands:
            e = summarise(index, records, surname, tid)
            parts.append(f"{index.townlands[tid]['name_en']}: townland {show(e['townland'])}, parish {show(e['parish'])}")
    if not parts:
        if not mine:
            return "no record held in any source"
        placed = collections.Counter(index.townlands[r.townland]["name_en"] for r in mine if r.townland)
        top = ", ".join(f"{n} {c}" for n, c in placed.most_common(3))
        by_source = collections.Counter(r.source for r in mine)
        parts.append("residence not matched to a townland; held in " + ", ".join(f"{s} {by_source[s]}" for s in SOURCES if s in by_source)
                     + (f"; most in {top}" if top else ""))
    return "; ".join(parts)


def _skeleton(key):
    """A rough sound key: the first letter, then consonants only, with doubled letters merged. A registrar who heard a
    townland spelt it by ear, so vowels vary most."""
    if not key:
        return ""
    rest = re.sub(r"[aeiouy]", "", key[1:])
    return re.sub(r"(.)\1+", r"\1", key[0] + rest)


def place_leads(index, place, surname, limit=3, cutoff=0.45, exclude=()):
    """Townlands a residence as written may stand for, as leads for the user (never applied).

    The townland list covers the townlands around the three parishes, so a residence that matches none is most likely a
    misreading or a spelling by ear, and a lead is always worth giving. Candidates are held townland names and aliases,
    scored by spelling closeness to the part before the first comma or by closeness of a rough sound key (consonants),
    whichever is higher. Those at or above STRONG come first; the rest are ranked by whether the person's own surname is held there
    (records, as in `lookup`), then by score. Returns [(townland name, score, records of the surname there)]. The image decides which
    readings are possible, so a lead with no surname support is still a lead."""
    head = pm.key((place or '').split(',', 1)[0])
    if not head:
        return []
    records = index.usable(exclude)
    key = rsc.skey(surname or '')
    sound = _skeleton(head)

    def score(k):
        spelling = difflib.SequenceMatcher(None, head, k).ratio()
        heard = difflib.SequenceMatcher(None, sound, _skeleton(k)).ratio() * 0.9 if len(sound) > 2 else 0
        return max(spelling, heard)

    best = {tid: score(pm.key(r['name_en'])) for tid, r in index.townlands.items()}
    for a in pm.aliases().values():
        if a['logainm_id'] in index.townlands:
            best[a['logainm_id']] = max(best.get(a['logainm_id'], 0), score(pm.key(a['alias'])))
    out = []
    for tid, ratio in best.items():
        if ratio >= cutoff:
            held = len({(r.source, r.ref) for r in records if r.townland == tid and index.same(key, r.key)}) if key else 0
            out.append((index.townlands[tid]['name_en'], round(ratio, 2), held))
    # A near match by sound or spelling comes first whoever lives there; below that, the person's own surname decides.
    out.sort(key=lambda x: (x[1] < STRONG, x[2] == 0, -x[1], -x[2]))
    return out[:limit]


def show(counts):
    return f"{sum(counts.values())} (" + ", ".join(f"{s} {n}" for s, n in counts.items()) + ")" if counts else "none"


def lookup(index, args):
    hits = index.find_townland(args.townland)
    if len(hits) != 1:
        sys.exit(f"{args.townland!r} matches {len(hits)} townlands" +
                 (": give one of these ids: " + ", ".join(hits) if hits else ""))
    townland = hits[0]
    records = index.usable(args.exclude)
    print(f"{index.townlands[townland]['name_en']} (Logainm {townland}). Counts are records, parish includes the townland. "
          "Records not placed in a townland count for the parish only, where their DED lies in one parish.")
    if not args.surnames:
        held = collections.defaultdict(set)
        for r in records:
            if r.townland == townland:
                held[r.key].add((r.source, r.ref, r.surname))
        for _, seen in sorted(held.items(), key=lambda kv: (-len({x[:2] for x in kv[1]}), kv[0])):
            pairs = {x[:2] for x in seen}
            # spellings that differ only in capitals are one form; the mixed-case one is shown
            surname = " / ".join(sorted({x[2].casefold(): x[2] for x in sorted(seen, key=lambda x: x[2], reverse=True)}.values()))
            print(f"  {surname}: {len(pairs)} ({', '.join(s for s in SOURCES if any(p[0] == s for p in pairs))})")
        if not held:
            print("  no surnames held for this townland")
        return
    for surname in args.surnames:
        e = summarise(index, records, surname, townland)
        print(f"\n{surname}\n  townland: {show(e['townland'])}\n  parish:   {show(e['parish'])}")
        if e["forms"]:
            print(f"  forms: {', '.join(e['forms'])}" + (f"; dated events {e['years']}" if e["years"] else ""))
        if e["refs"]:
            print(f"  records: {', '.join(e['refs'])}")
        if not e["parish"]:
            key = rsc.skey(surname)
            close = sorted({r.surname for r in records if r.townland == townland and index.near(key, r.key)})
            print("  not held in the parish" + (f"; near forms in this townland: {', '.join(close)}" if close else ""))
    print("\nThe image decides which readings are possible. Absence does not rule a reading out.")


def differences(index, records):
    """A spelling held by one source for a townland, where a near spelling is held there by two or more others."""
    by_townland = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(list)))
    for r in records:
        if r.townland:
            by_townland[r.townland][r.key][r.source].append(r)
    for townland, keys in by_townland.items():
        for key, sources in keys.items():
            linked = {s for k, v in keys.items() if index.same(key, k) for s in v}
            if len(linked) != 1:
                continue
            source = next(iter(sources))
            options = []
            for other, others in keys.items():
                score = index.near(key, other)
                support = [s for s in SOURCES if s in others and s != source]
                if score and len(support) >= 2 and source not in others:
                    options.append((len(support), score, other, support))
            if not options:
                continue
            _, score, other, support = max(options)
            mine = sources[source]
            refs = sorted({r.ref for r in mine})
            yield {
                "logainm_id": townland, "townland": index.townlands[townland]["name_en"], "source": source,
                "surname": mine[0].surname, "records": len(refs), "refs": "; ".join(refs[:5]),
                "near_form": keys[other][support[0]][0].surname, "supported_by": "; ".join(support),
                "similarity": f"{score:.2f}", "status": "unreviewed", "note": "",
            }


def check(index, args):
    out = Path(args.out)
    keyed = lambda r: (r["logainm_id"], r["source"], rsc.skey(r["surname"]))
    old = {keyed(r): r for r in rows_of(out)} if out.is_file() else {}
    found = {keyed(r): r for r in differences(index, index.usable())}
    for k, row in old.items():
        decided = row["status"] != "unreviewed" or row["note"]
        if k in found:
            found[k]["status"], found[k]["note"] = row["status"], row["note"]
        elif decided:
            found[k] = row  # a recorded decision is never dropped
    rows = sorted(found.values(), key=lambda r: (r["townland"], r["logainm_id"], r["surname"], r["source"]))
    with open(out, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=REVIEW_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} differences; " + ", ".join(
        f"{s} {n}" for s, n in collections.Counter(r["source"] for r in rows).most_common()))
    print(f"written: {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")


def disagreements():
    """(row_id, townland text, first surname, second surname, ruled surname) where the two readers differed."""
    cfg = rsc.REGISTERS["tawnawilly"]
    for path in sorted((rsc.NLI / "tawnawilly" / "raw").glob("*_raw.csv")):
        for row in rows_of(path):
            if row.get("status") != "resolved" or not row.get("resolved_reading"):
                continue
            readings = [list(rsc.people(row[c] or "", row["record_type"], cfg["child_surname"]))
                        for c in ("reading_1", "reading_2", "resolved_reading")]
            if len({tuple(role for role, _, _ in r) for r in readings}) != 1:
                continue
            seen = set()
            for first, second, ruled in zip(*readings):
                names = [rsc.surname_of(x[1])[0] for x in (first, second, ruled)]
                if all(names) and rsc.skey(names[0]) != rsc.skey(names[1]) and tuple(names) not in seen:
                    seen.add(tuple(names))
                    yield row["row_id"], ruled[2], names[0], names[1], names[2]


def trial(index, args):
    """Would the evidence alone have chosen the adjudicated surname? The whole Tawnawilly register is left out."""
    records = [r for r in index.records if r.source != "Tawnawilly register"]
    parish = rsc.REGISTERS["tawnawilly"]["civil_parish"]
    places = rsc.place_index(parish)
    by_key = collections.defaultdict(list)
    for r in records:
        by_key[r.key].append(r)

    def weight(surname, townland):
        key = rsc.skey(surname)
        mine = [r for k in {key} | index.variants.get(key, set()) for r in by_key.get(k, [])]
        census = lambda r: r.source.startswith("census")
        griffiths = lambda r: r.source == "Griffith's"
        other = lambda r: not census(r) and not griffiths(r)
        return tuple(len({(r.source, r.ref) for r in mine if kind(r) and where(r)})
                     for where in (lambda r: townland and r.townland == townland, lambda r: r.parish == parish)
                     for kind in (census, griffiths, other))

    result = collections.defaultdict(list)
    for row_id, place, first, second, ruled in disagreements():
        if index.same(rsc.skey(first), rsc.skey(second)):
            result["same family either way"].append((row_id, first, second, ruled))
            continue
        if not any(index.same(rsc.skey(ruled), rsc.skey(c)) for c in (first, second)):
            result["ruling was a third reading"].append((row_id, first, second, ruled))
            continue
        tids = rsc.resolve_place(place, places)
        townland = tids[0] if len(tids) == 1 else ""
        a, b = weight(first, townland), weight(second, townland)
        if a == b:
            verdict = "no signal"
        else:
            verdict = "helped" if index.same(rsc.skey(first if a > b else second), rsc.skey(ruled)) else "misled"
        result[verdict].append((row_id, first, second, ruled))
    print(f"{sum(map(len, result.values()))} adjudicated surname disagreements in the Tawnawilly register")
    for verdict, cases in sorted(result.items()):
        print(f"\n{verdict}: {len(cases)}")
        for row_id, first, second, ruled in cases:
            print(f"  {row_id}: {first} / {second}, ruled {ruled}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("lookup", help="evidence for a townland, or for candidate readings there")
    p.add_argument("townland")
    p.add_argument("surnames", nargs="*")
    p.add_argument("--exclude", action="append", default=[], metavar="REF")
    p = sub.add_parser("check", help="list cross-source spelling differences for review")
    p.add_argument("--out", default=str(OUT))
    sub.add_parser("trial", help="test against adjudicated Tawnawilly readings")
    args = ap.parse_args(argv)
    {"lookup": lookup, "check": check, "trial": trial}[args.command](Index(), args)


if __name__ == "__main__":
    main()
