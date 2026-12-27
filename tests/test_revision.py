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


def test_locked_unit_provenance():
    original = parse(CLIP)
    assert revise(original, "set width to 2.4cm") == original
    assert revise(original, "set depth to 0.5in")["values_um"]["depth"] == 12700


def test_decimal_leading_dot():
    assert parse("clip .5mm clearance")["values_um"]["clearance"] == 500


def test_moving_datum():
    original = parse(CLIP + " offset 1mm")
    frames = compile_part(original)[1]["focus_frames"]
    assert frames[1]["seat_center2_um"] == [26000, 12000, 10000]
    changed = revise(original, "set diameter 7mm and offset 2mm")
    next_frames = compile_part(changed)[1]["focus_frames"]
    assert next_frames[0] == frames[0]
    assert next_frames[1]["seat_center2_um"] == [28000, 12000, 11000]
