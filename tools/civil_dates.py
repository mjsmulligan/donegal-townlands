"""Dates of the civil records as written, and when each may be published (WP24).

One rule for the whole civil records workflow (source check, observations and story). A record may be published once
the full anniversary has passed: births 100 years, marriages 75, deaths 50 (CLAUDE.md). It is public on the
anniversary itself. Where the date is not a single full day, the latest day it could be is used:

  full date                        that day (29 February reaches its anniversary on 1 March in a common year)
  month and year, or unclear day   the last day of that month
  year only, or anything unclear   31 December of the latest year written
  no year                          never public
"""
import calendar
import datetime
import re

LIMIT = {'births': 100, 'marriages': 75, 'deaths': 50}

MONTHS = {'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'jun': 6, 'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10,
          'nov': 11, 'dec': 12}
ONES = {'first': 1, 'second': 2, 'third': 3, 'fourth': 4, 'fifth': 5, 'sixth': 6, 'seventh': 7, 'eighth': 8, 'ninth': 9,
        'tenth': 10, 'eleventh': 11, 'twelfth': 12, 'thirteenth': 13, 'fourteenth': 14, 'fifteenth': 15,
        'sixteenth': 16, 'seventeenth': 17, 'eighteenth': 18, 'nineteenth': 19, 'twentieth': 20, 'thirtieth': 30}
TENS = {'twenty': 20, 'thirty': 30}


def day_from_words(words):
    """'Twenty first' -> 21, 'Fourth' -> 4, 'Thirtieth' -> 30; None when it is not a day in words."""
    words = [w.lower().strip('.,') for w in words]
    if len(words) == 1 and words[0] in ONES:
        return ONES[words[0]]
    if len(words) == 2 and words[0] in TENS and words[1] in ONES and ONES[words[1]] < 10:
        return TENS[words[0]] + ONES[words[1]]
    return None


def is_month(token):
    """A month written in full or short ('February', 'Feb', 'Sept'). A day in words never starts like one."""
    t = token.lower()
    return token.isalpha() and len(t) >= 3 and t[:3] in MONTHS and t not in ONES and t not in TENS


def _parts(text):
    """(year, month, day, tokens) read from a date as written; day, month or year is None when not read."""
    tokens = re.findall(r"[A-Za-z]+|\d+", text)
    year = next((int(t) for t in tokens if re.fullmatch(r'\d{4}', t)), None)
    month = next((MONTHS[t[:3].lower()] for t in tokens if is_month(t)), None)
    before = []
    for t in tokens:
        if is_month(t):
            break
        before.append(t)
    nums = [t for t in before if t.isdigit()]
    if nums and len(nums[0]) <= 2:
        day = int(nums[0])
    else:
        day = day_from_words([t for t in before if t.isalpha() and t.lower() not in ('st', 'nd', 'rd', 'th')])
    return year, month, day, tokens


def parse_date(text):
    """(iso, precision) for a date as written. '16th February 1878' and '20 Sept 1879' are days, 'Twenty first
    August 1918' is read from the words, 'Feb 1878' is a month and '1867' a year. Anything else is ('', 'none'):
    a date the clerk or the study left unclear is not guessed."""
    text = (text or '').strip()
    if not text:
        return '', 'none'
    if re.fullmatch(r'\d{4}', text):
        return text, 'year'
    year, month, day, _ = _parts(text)
    if year is None or month is None:
        return '', 'none'
    try:
        if day:
            return datetime.date(year, month, day).isoformat(), 'day'
    except ValueError:
        return '', 'none'
    return f'{year:04d}-{month:02d}', 'month'


def impossible(text):
    """True for a date that reads as a day, month and year that no calendar holds (31 February 1880)."""
    year, month, day, _ = _parts((text or '').strip())
    return bool(year and month and day) and parse_date(text)[1] == 'none'


def _month_end(year, month):
    return datetime.date(year, month, calendar.monthrange(year, month)[1])


def latest_date(text):
    """The latest day a date as written (or an ISO date, month or year) could be, or None when it has no year."""
    text = (text or '').strip()
    iso = re.fullmatch(r'(\d{4})-(\d\d)(?:-(\d\d))?', text)
    if iso:
        y, m, d = (int(x) if x else None for x in iso.groups())
        try:
            return datetime.date(y, m, d) if d else _month_end(y, m)
        except ValueError:
            return datetime.date(y, 12, 31)
    years = [int(y) for y in re.findall(r'\b(1[5-9]\d\d|20\d\d)\b', text)]
    if not years:
        return None
    year, month, day, tokens = _parts(text)
    if len(years) == 1 and month and sum(is_month(t) for t in tokens) == 1:
        precision = parse_date(text)[1]
        short = [t for t in tokens if t.isdigit() and len(t) <= 2]
        if precision == 'day' and len(short) <= 1:
            return datetime.date(year, month, day)
        if precision in ('day', 'month'):
            return _month_end(year, month)
    return datetime.date(max(years), 12, 31)


def eligible_from(text, kind):
    """The first day a record of `kind` (births, marriages, deaths) with this date may be published, or None."""
    d = latest_date(text)
    if d is None:
        return None
    try:
        return d.replace(year=d.year + LIMIT[kind])
    except ValueError:                       # 29 February into a common year
        return datetime.date(d.year + LIMIT[kind], 3, 1)


def eligible(text, kind, today):
    first = eligible_from(text, kind)
    return first is not None and today >= first
