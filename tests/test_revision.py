import pytest

from solid.compiler import compile_part
from solid.intent import parse, revise, Fault
from test_clip import CLIP


def test_lock_and_tolerance():
    original = parse(CLIP)
    changed = revise(original, "Change clearance to .4mm")
    assert compile_part(changed)[1]["fit"]["interval_um"] == [300, 500]
    assert original["values_um"]["clearance"] == 300
    with pytest.raises(Fault, match="locked"):
        revise(changed, "set width to 2cm")


@pytest.mark.parametrize(
    "field,value",
    [
        ("version", True),
        ("profile", "obsolete"),
        ("locked", ["missing"]),
        ("values_um", {"width": 200}),
    ],
)
def test_invalid_document(field, value):
    with pytest.raises(Fault):
        compile_part(parse(CLIP) | {field: value})


def test_substitution():
    program = parse(CLIP.replace("wall 2mm", "wall 1mm"))
    compile_part(program)
    with pytest.raises(Fault, match="bead"):
        compile_part(program | {"profile": "petg"})
