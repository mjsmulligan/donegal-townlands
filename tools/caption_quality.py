"""Readability warnings for story captions (docs/TOWNLAND_STORY_SPEC.md, section 4.4).

Editorial guidance only: a warning never fails a build and no caption is shortened or rewritten. The same
thresholds apply to authored and generated captions. Preferred: one to three sentences and 15 to 35 words.
Shorter captions are not warned about. It reads nothing and writes nothing."""
import re

MAX_WORDS = 45              # more than this in a caption is warned
MAX_SENTENCES = 3
MAX_SENTENCE_WORDS = 30     # more than this in one sentence is warned
_ABBREVIATIONS = ('St.', 'Mr.', 'Mrs.', 'Dr.', 'Fr.', 'Rev.', 'Co.', 'No.')


def sentences(caption):
    """The sentences of a caption. A full stop after a common abbreviation or a single initial does not end one."""
    out, held = [], ''
    for piece in re.split(r'(?<=[.!?])\s+', caption.strip()):
        held = (held + ' ' + piece).strip()
        last = held.split()[-1] if held else ''
        if last in _ABBREVIATIONS or re.fullmatch(r'[A-Z]\.', last):
            continue
        if held:
            out.append(held)
        held = ''
    return out + ([held] if held else [])


def measure(caption):
    found = sentences(caption)
    return {'words': len(caption.split()), 'sentences': len(found),
            'longest': max((len(s.split()) for s in found), default=0)}


def problems(caption):
    m = measure(caption)
    out = []
    if m['words'] > MAX_WORDS:
        out.append(f'over {MAX_WORDS} words')
    if m['sentences'] > MAX_SENTENCES:
        out.append(f'more than {MAX_SENTENCES} sentences')
    if m['longest'] > MAX_SENTENCE_WORDS:
        out.append(f'a sentence of {m["longest"]} words')
    return out


def warnings(doc):
    """One line for each caption of a story that is outside the guidance, with its beat id and counts."""
    out = []
    for b in (b for c in doc['chapters'] for b in c['beats']):
        found = problems(b['caption'])
        if found:
            m = measure(b['caption'])
            out.append(f'{b["id"]}: {m["words"]} words, {m["sentences"]} sentences: {", ".join(found)}')
    return out
