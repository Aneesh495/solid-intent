import pytest

from solid.compiler import compile_part
from solid.intent import parse, Fault
from solid.oracle import check_geometry, delta, check_profile
from solid.readback import load_stl
from solid.mesh import stl
from test_clip import CLIP
from test_assembly import ENCLOSURE
from test_workshop import SIZE


@pytest.mark.parametrize(
    "request_text",
    [
        CLIP,
        ENCLOSURE,
        f"box {SIZE} radius 4mm",
        f"organizer {SIZE} divider 11mm",
        f"bracket {SIZE} fastener 4mm clearance .3mm",
        f"knob {SIZE} shaft 5mm clearance .2mm",
        f"adapter {SIZE} shaft 4mm port 8mm clearance .4mm",
    ],
)
def test_sections(request_text):
    p = parse(request_text)
    parts = load_stl(stl(compile_part(p)[0]))
    assert check_geometry(p, parts) >= 2
    parts[0].apply_translation([0.1, 0, 0])
    with pytest.raises(Fault, match="section|Fillet|lid clearance"):
        check_geometry(p, parts)


def test_delta():
    before, after = (
        load_stl(stl(compile_part(parse(req))[0]))[0]
        for req in (CLIP, CLIP.replace(".3mm", ".5mm"))
    )
    assert delta(before, after, 6000)["removed_mm2"] == 2.4


def test_profile_drift():
    p = parse(CLIP)
    report = compile_part(p)[1]
    check_profile(p, report)
    report["fit"]["interval_um"][0] = 0
    with pytest.raises(Fault, match="tolerance"):
        check_profile(p, report)
