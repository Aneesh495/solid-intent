import pytest

from solid.intent import parse, Fault
from solid.compiler import compile_part

ENCLOSURE = (
    "keyed enclosure width 40mm depth 30mm height 20mm wall 2mm clearance .2mm key 6mm offset 3mm"
)


def test_lid():
    parts, report = compile_part(parse(ENCLOSURE))
    assert len(parts) == 2
    tray, lid = report["parts"]
    assert tray["bounds_um"][1] == [40000, 30000, 20000]
    assert lid["bounds_um"][0] == [45000, 0, 0]
    assert tray["volume6_um3"] == 6 * 10**9 * (40 * 30 * 20 - 36 * 26 * 18 - 6.4 * 2)
    assert lid["volume6_um3"] == 6 * 10**9 * (40 * 30 * 2 + 35.6 * 25.6 * 2 + 6 * 2)


def test_independent_insertion():
    from solid.mesh import stl
    from solid.oracle import check_assembly
    from solid.readback import load_stl

    program = parse(ENCLOSURE)
    parts = load_stl(stl(compile_part(program)[0]))
    check_assembly(program, parts)
    parts[1].apply_translation([0, -0.3, 0])
    with pytest.raises(Fault, match="intersects"):
        check_assembly(program, parts)


@pytest.mark.parametrize("change", ["key 36mm", "clearance 1mm", "offset 20mm"])
def test_bad_key(change):
    name = change.split()[0]
    with pytest.raises(Fault) as error:
        compile_part(
            parse(
                ENCLOSURE.replace(
                    {"key": "key 6mm", "clearance": "clearance .2mm", "offset": "offset 3mm"}[name],
                    change,
                )
            )
        )
    assert name in error.value.fields
