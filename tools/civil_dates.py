"""Dates of the civil records as written (WP24). No age limit is applied to civil records: they come from public
sources whose custodians have already applied their own privacy checks (DECISIONS.md, 2026-12-04)."""
import datetime
import re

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
        skip = ('st', 'nd', 'rd', 'th', 'day', 'of', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday')
        day = day_from_words([t for t in before if t.isalpha() and t.lower() not in skip])
        if not day and not before:           # month first, as a register writes it: 'November 27th 1906'
            after = tokens[len(before) + 1:len(before) + 2]
            if after and after[0].isdigit() and len(after[0]) <= 2:
                day = int(after[0])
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
