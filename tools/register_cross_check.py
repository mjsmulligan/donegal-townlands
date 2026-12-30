#!/usr/bin/env python3
"""Match parish-register baptisms and marriages to civil records already held, and show what differs.

Run before changing a stored register reading (docs/methods/source-profiles/tawnawilly-register.md).
It reads only. A match is evidence to weigh and cite, never a reason to rewrite the register string.

  python tools/register_cross_check.py TAW-B-p009-r94    # named rows
  python tools/register_cross_check.py --differences     # only the matches where something differs
  python tools/register_cross_check.py                   # every match
"""
import csv
import datetime as dt
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import place_match  # noqa: E402

NORMALISED = ROOT / "data/source/nli_parish/tawnawilly/normalised/tawnawilly_baptisms_normalised.csv"
BIRTHS = ROOT / "data/source/civil_records/births.csv"
MARRIAGE_ROWS = NORMALISED.with_name("tawnawilly_marriages_normalised.csv")
MARRIAGES = ROOT / "data/source/civil_records/marriages.csv"
MONTHS = "january february march april may june july august september october november december".split()
DAYS = ("first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth "
        "fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth").split()


def read(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def civil_date(text: str) -> dt.date | None:
    """'Thirtyfirst December 1873', '27 July 1913' or 'May 3rd 1880' as a date."""
    words = re.sub(r"[^a-z0-9 ]", "", text.lower().replace("-", "")).split()
    day = month = year = None
    for word in words:
        number = re.fullmatch(r"(\d+)(st|nd|rd|th)?", word)
        short = [i for i, name in enumerate(MONTHS, 1) if word in (name, name[:3])]
        if short:
            month = short[0]
        elif number and len(number[1]) == 4:
            year = int(number[1])
        elif number:
            day = int(number[1])
        elif word in DAYS:
            day = (day or 0) + DAYS.index(word) + 1
        elif word in ("twenty", "thirty"):
            day = 20 if word == "twenty" else 30
        else:
            for tens, value in (("twenty", 20), ("thirty", 30)):
                if word.startswith(tens) and word[len(tens):] in DAYS[:9]:
                    day = value + DAYS.index(word[len(tens):]) + 1
    try:
        return dt.date(year, month, day)
    except (TypeError, ValueError):
        return None


def close(a: str, b: str) -> bool:
    a, b = (re.sub(r"[^a-z]", "", s.lower()) for s in (a, b))
    return bool(a and b) and SequenceMatcher(None, a, b).ratio() >= 0.7


def born_near(born: dt.date, baptised: str) -> bool:
    """A birth from two months before the baptism (or the month, if the day is lost) to a few days after."""
    try:
        parts = [int(p) for p in baptised.split("-")]
        start = dt.date(parts[0], parts[1], parts[2] if len(parts) > 2 else 1)
    except (ValueError, IndexError):
        return False
    after = 5 if len(parts) > 2 else 31
    return -60 <= (born - start).days <= after


def matches(rows: list[dict] | None = None, births: list[dict] | None = None) -> list[dict]:
    rows = read(NORMALISED) if rows is None else rows
    births = read(BIRTHS) if births is None else births
    held, aliases = place_match.townlands(), place_match.aliases()
    parish = place_match.townland_ids(civil_parish_id=place_match.REGISTER_PARISH["tawnawilly"])

    def place_id(text: str) -> str:
        return place_match.resolve(text, held, aliases, prefer=parish, first_segment=True)[0]
    out = []
    for birth in births:
        born = civil_date(birth["date_born"])
        father = birth["father_name"].split()
        child = birth["child_name"].split()
        if not (born and father and child):
            continue
        maiden = birth["mother_name"].split("formerly")[-1].strip() if "formerly" in birth["mother_name"] else ""
        for row in rows:
            if not (born_near(born, row["date_iso"])
                    and close(child[0], row["child_forename"])
                    and close(father[-1], row["father_surname"])
                    and close(father[0], row["father_forename"])
                    and (not maiden or not row["mother_surname"] or close(maiden, row["mother_surname"]))):
                continue
            place = birth["place_born"]
            civil_id = place_id(place)
            written = row["townland_as_written"]
            out.append({
                "row_id": row["row_id"], "civil_id": birth["row_id"], "civil_place": place,
                "as_written": written, "townland": row["townland"],
                "written_agrees": bool(civil_id) and place_id(written) == civil_id,
                "townland_agrees": bool(civil_id) and place_id(row["townland"]) == civil_id,
            })
    return out


def same(a: str, b: str) -> bool:
    a, b = (re.sub(r"[^a-z]", "", s.lower()) for s in (a, b))
    return a == b


def marriage_matches(rows: list[dict] | None = None, civil: list[dict] | None = None) -> list[dict]:
    """Register marriages with a civil record of the same couple within six weeks."""
    rows = read(MARRIAGE_ROWS) if rows is None else rows
    civil = read(MARRIAGES) if civil is None else civil
    out = []
    for record in civil:
        married = civil_date(record["date_married"])
        groom, bride = record["groom_name"].split(), record["bride_name"].split()
        if record["provenance"] != "image_read" or not married or len(groom) < 2 or len(bride) < 2:
            continue
        for row in rows:
            try:
                date = dt.date.fromisoformat(row["date_iso"])
            except ValueError:
                continue
            if not (abs((married - date).days) <= 45
                    and close(groom[0], row["groom_forename"]) and close(groom[-1], row["groom_surname"])
                    and close(bride[0], row["bride_forename"]) and close(bride[-1], row["bride_surname"])):
                continue
            differs = []
            if married != date:
                differs.append(f"date: register {date}, civil {married}")
            for label, written, other in (
                    ("groom surname", row["groom_surname"], groom[-1]),
                    ("bride surname", row["bride_surname"], bride[-1]),
                    ("witness 1", row["witness1"], record["witness_1"]),
                    ("witness 2", row["witness2"], record["witness_2"])):
                if written and other and not same(written, other):
                    differs.append(f'{label}: register "{written}", civil "{other}"')
            out.append({"row_id": row["row_id"], "civil_id": record["row_id"], "differs": differs})
    return out


def baptism_differences(found: list[dict]) -> list[dict]:
    """The baptism matches in the same shape as the marriage ones: what the written place says against civil."""
    for m in found:
        m["differs"] = ([f'place: register "{m["as_written"]}", civil "{m["civil_place"]}"']
                        if m["as_written"] and not m["written_agrees"] else [])
    return found


def main(argv: list[str]) -> int:
    found = baptism_differences(matches()) + marriage_matches()
    named = [a for a in argv if a != "--differences"]
    if named:
        found = [m for m in found if m["row_id"] in named]
        for row_id in named:
            if not any(m["row_id"] == row_id for m in found):
                print(f"{row_id}: no civil record matched")
    if "--differences" in argv:
        found = [m for m in found if m["differs"]]
    for m in found:
        print(f'{m["row_id"]} {m["civil_id"]}: {"; ".join(m["differs"]) or "agrees"}')
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
