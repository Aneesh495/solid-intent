from solid.compiler import compile_part
from solid.intent import parse, Fault, revise
from solid.templates import TEMPLATES
import pytest


def test_clip_bounds():
    p = parse(TEMPLATES["clip"])
    limits = compile_part(p)[1]["intervals_um"]
    assert limits["width"][0] == 10600
    assert limits["height"][0] == 5000
    assert limits["diameter"][1] == 12000
    with pytest.raises(Fault, match="centerline"):
        compile_part(revise(p, "set diameter 12.001mm"))


@pytest.mark.parametrize("family", TEMPLATES)
def test_single_edit_bounds(family):
    p = parse(TEMPLATES[family])
    limits = compile_part(p)[1]["intervals_um"]
    for name, (lo, hi) in limits.items():
        assert lo <= p["values_um"][name] <= hi
        if family == "box":
            continue
        for value in (lo, hi):
            compile_part(p | {"values_um": p["values_um"] | {name: value}})
