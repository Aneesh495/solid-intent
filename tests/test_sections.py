from solid.compiler import compile_part, substitutions
from solid.intent import parse
from solid.sections import cross_section
from test_clip import CLIP
from test_assembly import ENCLOSURE


def test_orientation():
    _, report = compile_part(parse(CLIP.replace("8mm", "10mm") + " lip .8mm"))
    part = report["parts"][0]
    assert part["orientations"]["Z"]["unsupported_um2"] == 2 * 800 * 12000
    assert part["orientations"]["Y"]["unsupported_um2"] == 0
    assert report["fit"]["snap_required"]
    assert part["min_run_um"] == 2000
    assert part["layer_analysis"]["unsupported_um2"] == 2 * 800 * 12000
    assert part["layer_analysis"]["sample_count"] == 50
    assert part["layer_analysis"]["disconnected_layers"] == []


def test_registered():
    _, report = compile_part(parse(ENCLOSURE))
    assert report["fit"]["tab_um"] == [[20000, 27800, 18000], [26000, 28800, 20000]]
    assert report["min_wall_um"] == 1000
    assert substitutions(parse(ENCLOSURE))["petg"]["code"] == "thin_key"


def test_half_open():
    part = compile_part(parse(CLIP))[1]["parts"][0]
    assert len(cross_section(part["planes_um"], part["cells"], 2, 1999)) == 3
    assert len(cross_section(part["planes_um"], part["cells"], 2, 2000)) == 2
