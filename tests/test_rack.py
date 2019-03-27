import pytest
from solid.intent import parse, revise, Fault
from solid.templates import TEMPLATES
from solid.bundle import render, verify, pack


def test_regeneration():
    original = parse(TEMPLATES["rack"])
    files, _, report = render(original)
    assert report["fit"]["channels"] == 4
    assert verify(pack(files), original)["size_um"] == [42000, 15000, 10000]
    changed = revise(original, "change diameter to 8mm and clearance to .5mm")
    with pytest.raises(Fault, match="neighboring"):
        render(changed)
    updated = revise(original, "set diameter to 7mm")
    assert render(updated)[2]["fit"]["channels"] == 4
    assert render(revise(original, "set pitch 15mm"))[2]["fit"]["channels"] == 3


def test_discrete_bounds():
    original = parse(TEMPLATES["rack"])
    with pytest.raises(Fault, match="six"):
        render(revise(original, "set pitch 33mm"))
    with pytest.raises(Fault, match="locked"):
        revise(original, "set width 44mm")
