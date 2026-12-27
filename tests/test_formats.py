import pytest

from solid.compiler import compile_part
from solid.formats import three_mf
from solid.mesh import stl
from solid.readback import load_3mf, load_stl, inspect
from solid.intent import parse, Fault
from test_clip import CLIP
from test_assembly import ENCLOSURE


@pytest.mark.parametrize(
    "request_text", [CLIP, ENCLOSURE, "box width 30mm depth 20mm height 10mm wall 2mm radius 4mm"]
)
def test_roundtrip(request_text):
    parts, report = compile_part(parse(request_text))
    assert three_mf(parts) == three_mf(parts)
    for data, reader in [(three_mf(parts), load_3mf), (stl(parts), load_stl)]:
        loaded = reader(data)
        assert len(inspect(loaded, report)) == len(parts)
        loaded[0].apply_scale(0.1)
        with pytest.raises(Fault, match="bounds"):
            inspect(loaded, report)
