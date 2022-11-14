import io

import pytest
import trimesh

from solid.compiler import compile_part
from solid.intent import Fault, parse
from solid.mesh import stl

CLIP = "Make a cable clip with lock width 24 mm depth 12mm height 8mm wall 2mm diameter 6mm clearance .3mm"


def test_clip():
    parts, report = compile_part(parse(CLIP))
    loaded = trimesh.load_mesh(io.BytesIO(stl(parts)), file_type="stl")
    assert loaded.is_volume
    assert loaded.volume == pytest.approx((24 * 8 - 6.6 * 6) * 12)
    assert report["fit"]["mating_surfaces"][0]["opening_um"] == 6600


@pytest.mark.parametrize(
    "request_text,code",
    [
        ("clip", "measurement"),
        (CLIP.replace("24", "9"), "fit"),
        (CLIP.replace("12mm", "12in"), "units"),
        (CLIP + " width 10mm", "duplicate"),
    ],
)
def test_reject(request_text, code):
    with pytest.raises(Fault) as error:
        compile_part(parse(request_text))
    assert error.value.code == code
