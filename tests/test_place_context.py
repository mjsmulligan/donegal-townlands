"""Place context pack (tools/place_context.py): read only, built from the existing register."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import place_context as pc  # noqa: E402


def test_parish_pack_lists_townlands_aliases_and_outside_places():
    text = "\n".join(pc.build(["Drumhome"]))
    assert "Townlands of Drumhome (106)" in text
    assert "Aghadowey" in text and "also written" in text
    assert "Not townlands" in text and "Outside places already identified" in text
    assert "Context-assisted" in text


def test_near_pack_starts_with_the_townland_and_crosses_parishes():
    lines = pc.build(near="Cullionboy")
    assert lines[2].lstrip().startswith("Cullionboy")
    assert any("Drumhome" in l for l in lines)


def test_unknown_parish_exits():
    with pytest.raises(SystemExit):
        pc.build(["Nowhere"])
