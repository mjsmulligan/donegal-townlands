"""Register marriages placed from other records (data/source/nli_parish/tawnawilly/normalised/links.csv)."""
import datetime

from tools import build_story as bs, events as bt

TODAY = datetime.date(2026, 12, 28)


def _cards():
    inputs, _ = bs.collect('cullionboy', TODAY)
    doc, _ = bs.generate(*inputs['args'])
    return [b for c in doc['chapters'] for b in c['beats']]


def _using(beats, row_id):
    return [b for b in beats if any(i.endswith(':marriage:' + row_id) for i in b['evidence']['events'])]


def test_borrowed_townland_names_the_child_record():
    (card,) = _using(_cards(), 'TAW-M-p037-r12')
    assert 'when a child was baptised on 18 March 1874' in card['caption']
    assert 'cullionboy:baptism:TAW-B-p010-r115' in card['evidence']['events']


def test_civil_and_parish_entries_share_one_card():
    cards = _using(_cards(), 'TAW-M-p042-r89')
    assert len(cards) == 1 and cards[0]['kind'] == 'familycivil'
    assert 'both the civil and parish registers' in cards[0]['caption']
    assert cards[0]['transcript']['title'] == 'Marriage records'
    assert not any(r['ref'] == 'Witnesses' for r in cards[0]['transcript']['rows'])


def test_places_come_from_the_linked_records():
    places = bt.linked_places(bt.REGISTERS['tawnawilly'])['TAW-M-p041-r75']
    assert {p['source'] for p in places} >= {'civil_marriage', 'child_birth'}
    (first,) = bt.places_here(places, '14271')     # Aghlem: the earliest child born there, not every child
    assert first['source'] == 'child_birth' and first['iso'].startswith('1882')
