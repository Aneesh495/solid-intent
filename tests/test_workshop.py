import pytest

from solid.compiler import compile_part
from solid.intent import parse, Fault

SIZE = "width 28mm depth 24mm height 16mm wall 2mm"


@pytest.mark.parametrize(
    "name,extra,volume",
    [
        ("box", "", 28 * 24 * 16 - 24 * 20 * 14),
        ("organizer", "divider 11mm", 28 * 24 * 16 - 22 * 20 * 14),
        ("bracket", "fastener 4mm clearance .5mm", 28 * 2 * (24 + 14) - 2 * 25 * 2),
        ("knob", "shaft 5mm clearance .5mm", 28 * 24 * 16 - 36 * 14),
        ("adapter", "shaft 5mm port 3mm clearance .5mm", 28 * 24 * 16 - (36 + 16) * 8),
    ],
)
def test_workshop(name, extra, volume):
    _, report = compile_part(parse(f"{name} {SIZE} {extra}"))
    assert report["parts"][0]["volume6_um3"] == volume * 6 * 10**9


def test_bridge():
    with pytest.raises(Fault, match="bridge"):
        compile_part(parse(f"bracket {SIZE} fastener 8mm clearance .5mm"))
